"""Gera os arquivos de entrada do SUMO para um cenário: postos ativos e rotas."""

import random
import re
import subprocess
import sys
from functools import lru_cache

import config

COMPRIMENTO_MAXIMO_DO_POSTO_M = 16.0
FOLGA_NO_FIM_DA_FAIXA_M = 2.0


@lru_cache(maxsize=1)
def _texto_da_rede():
    return config.ARQUIVO_REDE.read_text()


def comprimento_da_faixa(rede_xml, edge):
    padrao = f'lane id="{re.escape(edge)}_0"[^/]*length="([^"]+)"'
    encontrado = re.search(padrao, rede_xml)
    return float(encontrado.group(1)) if encontrado else None


def fim_do_posto(comprimento_da_faixa_m):
    """Posição final do posto na faixa, sem ultrapassar o fim da rua."""
    if comprimento_da_faixa_m is None:
        return COMPRIMENTO_MAXIMO_DO_POSTO_M
    return min(
        COMPRIMENTO_MAXIMO_DO_POSTO_M,
        comprimento_da_faixa_m - FOLGA_NO_FIM_DA_FAIXA_M,
    )


def xml_dos_postos(postos, rede_xml):
    potencia_w = int(config.POTENCIA_KW * 1000)
    linhas = ["<additional>"]
    for posto in postos:
        fim = fim_do_posto(comprimento_da_faixa(rede_xml, posto.edge))
        faixa = f'lane="{posto.edge}_0" startPos="0.0" endPos="{fim:.1f}"'
        linhas += [
            f'    <parkingArea id="{posto.id}" {faixa} roadsideCapacity="{posto.capacidade}">',
            f'        <param key="name" value="Posto {posto.id}"/>',
            "    </parkingArea>",
            f'    <chargingStation id="cs_{posto.id}" {faixa} power="{potencia_w}" efficiency="{config.EFICIENCIA}">',
            f'        <param key="name" value="Charger {posto.id}"/>',
            "    </chargingStation>",
        ]
    linhas.append("</additional>")
    return "\n".join(linhas) + "\n"


def gerar_arquivo_dos_postos(postos):
    config.ARQUIVO_POSTOS.write_text(xml_dos_postos(postos, _texto_da_rede()))


def trocar_tipos_de_veiculo(rotas_xml, seed):
    """Distribui a frota entre os modelos de veículo elétrico."""
    rng = random.Random(seed)
    return re.sub(
        r'type="[^"]*"',
        lambda _: f'type="{rng.choice(config.TIPOS_EV)}"',
        rotas_xml,
    )


def gerar_rotas(seed):
    """Gera as viagens aleatórias da frota (randomTrips + duarouter)."""
    sumo = config.sumo_home()
    viagens = config.PASTA_SIMULACAO / "viagens_temp.xml"
    rotas = config.ARQUIVO_ROTAS

    subprocess.run(
        [
            sys.executable, str(sumo / "tools" / "randomTrips.py"),
            "-n", str(config.ARQUIVO_REDE),
            "-o", str(viagens),
            "--seed", str(seed),
            "-p", str(config.INTERVALO_ENTRE_VEICULOS_S),
            "-b", "0", "-e", str(config.DURACAO_GERACAO_S),
            "--vehicle-class", "passenger",
            "--validate",
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            str(sumo / "bin" / "duarouter"),
            "-n", str(config.ARQUIVO_REDE),
            "-t", str(viagens),
            "-o", str(rotas),
            "--ignore-errors",
            "--no-warnings",
        ],
        check=True,
        capture_output=True,
    )

    rotas.write_text(trocar_tipos_de_veiculo(rotas.read_text(), seed))

    for temporario in config.PASTA_SIMULACAO.glob("*.alt.xml"):
        temporario.unlink()
    viagens.unlink(missing_ok=True)
