import random

from bateria import sortear_soc_inicial, tempo_de_recarga_s


def test_demanda_100_coloca_todos_no_grupo_critico():
    rng = random.Random(42)
    cargas = [sortear_soc_inicial(rng, 100) for _ in range(500)]
    assert all(10.0 <= carga <= 25.0 for carga in cargas)


def test_demanda_0_coloca_todos_no_grupo_confortavel():
    rng = random.Random(42)
    cargas = [sortear_soc_inicial(rng, 0) for _ in range(500)]
    assert all(60.0 <= carga <= 90.0 for carga in cargas)


def test_fracao_do_grupo_critico_acompanha_a_demanda():
    rng = random.Random(7)
    cargas = [sortear_soc_inicial(rng, 20) for _ in range(10_000)]
    fracao_critica = sum(carga <= 25.0 for carga in cargas) / len(cargas)
    assert 0.18 < fracao_critica < 0.22


def test_mesma_semente_gera_a_mesma_frota():
    primeira = [sortear_soc_inicial(random.Random(137), 15) for _ in range(5)]
    segunda = [sortear_soc_inicial(random.Random(137), 15) for _ in range(5)]
    assert primeira == segunda


def test_tempo_de_recarga_a_500_kw():
    assert tempo_de_recarga_s(500_000) == 3600.0
    assert tempo_de_recarga_s(25_000) == 180.0
