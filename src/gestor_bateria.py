"""Roda uma simulação e registra a demanda elétrica dos postos a cada passo.

A cada 10 passos, o gestor confere a bateria de cada veículo. Quando ela
chega a 30%, o veículo é desviado para o posto escolhido pela estratégia
balanced, recarrega e volta para a rota.

Uso:
    python src/gestor_bateria.py --seed 42 --demanda 20 --postos 8
    python src/gestor_bateria.py --gui    # abre o sumo-gui para acompanhar a frota
"""

import argparse
import logging
import random

import traci
from traci.constants import INVALID_DOUBLE_VALUE

import config
from bateria import sortear_soc_inicial, tempo_de_recarga_s
from cenario import gerar_arquivo_dos_postos
from estrategia import SituacaoDoPosto, distancia_valida, escolher_posto

AZUL = (0, 0, 255, 255)
VERDE = (0, 255, 0, 255)
PARADA_EM_ESTACIONAMENTO = 65

log = logging.getLogger(__name__)


class GestorBateria:
    def __init__(self, postos, demanda_pct, seed):
        self.postos = postos
        self.postos_por_id = {posto.id: posto for posto in postos}
        self.demanda_pct = demanda_pct
        self.rng = random.Random(seed)

        self.iniciados = set()
        self.desviados = set()
        self.no_posto = set()
        self.concluidos = set()
        self.destino = {}

    def checar(self, veiculo):
        rua = traci.vehicle.getRoadID(veiculo)
        capacidade = traci.vehicle.getParameter(veiculo, "device.battery.capacity")
        if not capacidade:
            return
        capacidade_wh = float(capacidade)

        if veiculo not in self.iniciados:
            self._definir_carga_inicial(veiculo, capacidade_wh)

        self._acompanhar_recarga(veiculo, rua, capacidade)

        carga_wh = float(traci.vehicle.getParameter(veiculo, "device.battery.chargeLevel"))
        carga_pct = (carga_wh / capacidade_wh) * 100.0
        if carga_pct <= config.LIMIAR_RECARGA_PCT and veiculo not in self.desviados:
            self._desviar(veiculo, energia_faltante_wh=capacidade_wh - carga_wh)

    def _definir_carga_inicial(self, veiculo, capacidade_wh):
        soc_pct = sortear_soc_inicial(self.rng, self.demanda_pct)
        carga_wh = (soc_pct / 100.0) * capacidade_wh
        traci.vehicle.setParameter(
            veiculo, "device.battery.actualBatteryCapacity", str(carga_wh)
        )
        self.iniciados.add(veiculo)

    def _acompanhar_recarga(self, veiculo, rua, capacidade):
        posto = self.postos_por_id.get(self.destino.get(veiculo))
        if posto is None:
            return

        if veiculo not in self.no_posto and rua == posto.edge:
            self.no_posto.add(veiculo)

        if veiculo in self.no_posto and veiculo not in self.concluidos and rua != posto.edge:
            traci.vehicle.setParameter(
                veiculo, "device.battery.actualBatteryCapacity", capacidade
            )
            traci.vehicle.setColor(veiculo, VERDE)
            self.concluidos.add(veiculo)

    def _desviar(self, veiculo, energia_faltante_wh):
        self.desviados.add(veiculo)

        situacoes = [
            SituacaoDoPosto(
                posto=posto,
                distancia_m=self._distancia_ate(veiculo, posto),
                ocupados=traci.parkingarea.getVehicleCount(posto.id),
                a_caminho=self._a_caminho(posto),
            )
            for posto in self.postos
        ]
        posto = escolher_posto(situacoes)
        self.destino[veiculo] = posto.id

        traci.vehicle.changeTarget(veiculo, posto.saida)
        traci.vehicle.setVia(veiculo, [posto.edge])
        traci.vehicle.rerouteTraveltime(veiculo)
        traci.vehicle.setStop(
            veiculo,
            posto.id,
            INVALID_DOUBLE_VALUE,
            0,
            tempo_de_recarga_s(energia_faltante_wh),
            PARADA_EM_ESTACIONAMENTO,
        )
        traci.vehicle.setColor(veiculo, AZUL)
        log.debug("%s desviado para %s", veiculo, posto.id)

    def _distancia_ate(self, veiculo, posto):
        try:
            distancia = traci.vehicle.getDrivingDistance(veiculo, posto.edge, 0.0)
        except traci.exceptions.TraCIException:
            distancia = None
        return distancia_valida(distancia)

    def _a_caminho(self, posto):
        return sum(
            1
            for veiculo in self.desviados
            if self.destino.get(veiculo) == posto.id and veiculo not in self.no_posto
        )


def comando_sumo(gui):
    if gui:
        binario = config.sumo_home() / "bin" / "sumo-gui"
        return [str(binario), "-c", str(config.ARQUIVO_SUMOCFG), "--start", "--delay", "50"]
    binario = config.sumo_home() / "bin" / "sumo"
    return [str(binario), "-c", str(config.ARQUIVO_SUMOCFG), "--no-step-log"]


def simular(seed, demanda_pct, n_postos, saida_csv, gui=False):
    """Roda um cenário e grava passo, carros carregando e demanda (kW) em saida_csv."""
    postos = config.BANCO_POSTOS[:n_postos]
    gerar_arquivo_dos_postos(postos)

    gestor = GestorBateria(postos, demanda_pct, seed)
    potencia_por_veiculo_kw = config.POTENCIA_KW / config.EFICIENCIA

    traci.start(comando_sumo(gui))
    try:
        with open(saida_csv, "w") as arquivo:
            arquivo.write("passo,carros_carregando,demanda_kw\n")
            passo = 0
            while traci.simulation.getMinExpectedNumber() > 0:
                traci.simulationStep()

                if passo % config.INTERVALO_DE_CHECAGEM == 0:
                    for veiculo in traci.vehicle.getIDList():
                        try:
                            gestor.checar(veiculo)
                        except (traci.exceptions.TraCIException, ValueError) as erro:
                            log.debug("%s ignorado neste passo: %s", veiculo, erro)

                carregando = sum(traci.parkingarea.getVehicleCount(p.id) for p in postos)
                arquivo.write(f"{passo},{carregando},{carregando * potencia_por_veiculo_kw}\n")
                passo += 1
    finally:
        traci.close()

    return gestor


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--demanda", type=int, default=10, help="%% da frota que precisa recarregar")
    parser.add_argument("--postos", type=int, default=18, help="quantidade de postos ativos (1 a 18)")
    parser.add_argument("--saida", default="demanda_energia.csv")
    parser.add_argument("--gui", action="store_true", help="abre o sumo-gui")
    args = parser.parse_args()

    gestor = simular(args.seed, args.demanda, args.postos, args.saida, args.gui)
    print(f"Desviados: {len(gestor.desviados)}  Recarregados: {len(gestor.concluidos)}")
    print(f"Demanda salva em {args.saida}")


if __name__ == "__main__":
    main()
