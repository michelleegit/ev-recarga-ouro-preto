"""Parâmetros do experimento, reunidos em um só lugar."""

import os
from pathlib import Path

from estrategia import Posto

RAIZ = Path(__file__).resolve().parent.parent
PASTA_SIMULACAO = RAIZ / "simulacao"
PASTA_RESULTADOS = RAIZ / "resultados"
PASTA_ANALISE = RAIZ / "analise"

ARQUIVO_SUMOCFG = PASTA_SIMULACAO / "osm.sumocfg"
ARQUIVO_REDE = PASTA_SIMULACAO / "osm.net.xml"
ARQUIVO_ROTAS = PASTA_SIMULACAO / "osm.rou.xml"
ARQUIVO_POSTOS = PASTA_SIMULACAO / "park_recarga.add.xml"


def sumo_home():
    """Pasta de instalação do SUMO: variável SUMO_HOME ou o pacote eclipse-sumo."""
    if "SUMO_HOME" in os.environ:
        return Path(os.environ["SUMO_HOME"])
    try:
        import sumo
    except ImportError:
        raise SystemExit(
            "SUMO não encontrado. Rode 'pip install -r requirements.txt' "
            "ou defina a variável SUMO_HOME."
        )
    return Path(sumo.SUMO_HOME)


# 18 locais candidatos em Ouro Preto. Com P postos ativos, usamos os P primeiros.
BANCO_POSTOS = [
    Posto("park_0", "115018787", "1030823817", 5),      # Rua Diogo de Vasconcelos (UFOP)
    Posto("park_1", "191983172", "-32827033#1", 5),     # Próximo à UFOP
    Posto("park_2", "114992222#3", "-385238524#5", 5),  # Avenida principal
    Posto("park_3", "32827034", "-194637434#1", 5),     # Centro
    Posto("park_4", "195322055", "900689411", 5),       # Saída norte
    Posto("park_5", "385834582#0", "115018804#0", 5),   # Bairro residencial
    Posto("park_6", "191983165", "115018780#0", 5),     # Zona comercial
    Posto("park_7", "385872864#0", "-182626847#2", 5),  # Bauxita
    Posto("park_8", "194639482#4", "-194635098#2", 5),  # Via expressa
    Posto("park_9", "385834582#1", "194005721#0", 5),   # Cruzamento central
    Posto("park_10", "385872864#2", "385872864#3", 5),  # Bairro sul
    Posto("park_11", "194005721#2", "194005721#3", 5),  # Via secundária
    Posto("park_12", "298631155#3", "298631155#4", 5),  # Acesso leste
    Posto("park_13", "385834585#0", "385834585#1", 5),  # Rota principal
    Posto("park_14", "114992222#6", "-385235939", 5),   # Trecho médio da avenida
    Posto("park_15", "115018789", "-264978815", 5),     # Zona UFOP 2
    Posto("park_16", "385872864#1", "385872864#2", 5),  # Extensão Bauxita
    Posto("park_17", "385872864#4", "-115018775", 5),   # Extremo Bauxita
]

# Experimento: 5 x 5 x 5 = 125 simulações
QUANTIDADES_DE_POSTOS = [3, 5, 8, 12, 18]
DEMANDAS_PCT = [5, 10, 15, 20, 30]
SEMENTES = [42, 137, 256, 512, 1024]

# Frota
TIPOS_EV = ["ev_zoe", "ev_id3", "ev_tesla"]
INTERVALO_ENTRE_VEICULOS_S = 3.6  # ~1000 veículos em 1 hora
DURACAO_GERACAO_S = 3600

# Bateria
LIMIAR_RECARGA_PCT = 30.0
SOC_GRUPO_CRITICO = (10.0, 25.0)
SOC_GRUPO_CONFORTAVEL = (60.0, 90.0)
INTERVALO_DE_CHECAGEM = 10  # passos de simulação

# Carregadores
POTENCIA_KW = 500.0
EFICIENCIA = 0.95
