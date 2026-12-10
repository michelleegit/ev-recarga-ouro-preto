import pandas as pd
import pytest

from analisar_resultados import metricas_do_cenario, resumir


def serie(carros):
    kw_por_carro = 500.0 / 0.95
    return pd.DataFrame({
        "passo": range(len(carros)),
        "carros_carregando": carros,
        "demanda_kw": [c * kw_por_carro for c in carros],
    })


def test_metricas_de_um_cenario_conhecido():
    metricas = metricas_do_cenario(serie([0, 1, 2, 2, 1]))
    kw = 500.0 / 0.95

    assert metricas["pico_kw"] == pytest.approx(2 * kw)
    assert metricas["fator_carga"] == pytest.approx(1.2 / 2)
    assert metricas["rampa_max"] == pytest.approx(kw * 60)
    assert metricas["pico_carros"] == 2
    assert metricas["duracao_pico_s"] == 2


def test_cenario_sem_recarga_tem_fator_de_carga_zero():
    assert metricas_do_cenario(serie([0, 0, 0]))["fator_carga"] == 0


def test_resumo_faz_a_media_das_sementes():
    metricas = pd.DataFrame({
        "P": [3, 3], "D": [5, 5], "Seed": [42, 137],
        "pico_kw": [100.0, 300.0], "fator_carga": [0.4, 0.6],
        "rampa_max": [10.0, 30.0], "pico_carros": [2, 4], "duracao_pico_s": [5, 15],
    })
    linha = resumir(metricas).iloc[0]

    assert linha["pico_kw_media"] == 200.0
    assert linha["fator_carga_media"] == pytest.approx(0.5)
    assert linha["pico_carros_media"] == 3.0
