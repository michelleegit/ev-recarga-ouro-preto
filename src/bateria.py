"""Modelo de bateria: carga inicial de cada veículo e tempo de recarga."""

from config import POTENCIA_KW, SOC_GRUPO_CONFORTAVEL, SOC_GRUPO_CRITICO


def sortear_soc_inicial(rng, demanda_pct):
    """Sorteia a carga inicial (%) de um veículo.

    Uma fração demanda_pct da frota vai para o grupo crítico, que logo
    precisa recarregar. O restante vai para o grupo confortável.
    """
    if rng.randint(1, 100) <= demanda_pct:
        return rng.uniform(*SOC_GRUPO_CRITICO)
    return rng.uniform(*SOC_GRUPO_CONFORTAVEL)


def tempo_de_recarga_s(energia_faltante_wh):
    return (energia_faltante_wh / (POTENCIA_KW * 1000)) * 3600.0
