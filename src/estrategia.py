"""Estratégia balanced: escolhe o posto de recarga para um veículo.

A pontuação de cada posto combina três fatores:

    score = ALFA * 1/distância + BETA * vagas_livres/capacidade - GAMA * tempo_de_fila

O posto de maior pontuação é o escolhido. Em caso de empate, vence o primeiro.
"""

from dataclasses import dataclass

ALFA = 1000.0
BETA = 50.0
GAMA = 2.0

SEGUNDOS_DE_FILA_POR_VEICULO = 10.0
DISTANCIA_INALCANCAVEL_M = 5000.0
DISTANCIA_MINIMA_M = 1.0


@dataclass(frozen=True)
class Posto:
    id: str
    edge: str
    saida: str
    capacidade: int


@dataclass(frozen=True)
class SituacaoDoPosto:
    posto: Posto
    distancia_m: float
    ocupados: int
    a_caminho: int


def distancia_valida(distancia_bruta):
    """Trata a distância devolvida pelo SUMO.

    Quando não existe rota até o posto, o SUMO devolve um valor negativo
    (INVALID_DOUBLE_VALUE) em vez de lançar exceção. Sem esse tratamento,
    o posto pareceria estar colado no veículo e ganharia a pontuação máxima.
    """
    if distancia_bruta is None or distancia_bruta < 0:
        return DISTANCIA_INALCANCAVEL_M
    return max(distancia_bruta, DISTANCIA_MINIMA_M)


def pontuar(situacao):
    capacidade = situacao.posto.capacidade
    vagas_livres = capacidade - situacao.ocupados
    excedente = max(0, situacao.ocupados + situacao.a_caminho - capacidade)
    tempo_de_fila = excedente * SEGUNDOS_DE_FILA_POR_VEICULO

    return (
        ALFA * (1.0 / situacao.distancia_m)
        + BETA * (vagas_livres / float(capacidade))
        - GAMA * tempo_de_fila
    )


def escolher_posto(situacoes):
    return max(situacoes, key=pontuar).posto
