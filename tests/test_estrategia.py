from estrategia import (
    DISTANCIA_INALCANCAVEL_M,
    Posto,
    SituacaoDoPosto,
    distancia_valida,
    escolher_posto,
    pontuar,
)

POSTO_A = Posto("A", "edge_a", "saida_a", 5)
POSTO_B = Posto("B", "edge_b", "saida_b", 5)
INVALID_DOUBLE_VALUE = -1073741824.0  # valor que o SUMO devolve quando não há rota


def situacao(posto, distancia_m, ocupados=0, a_caminho=0):
    return SituacaoDoPosto(posto, distancia_m, ocupados, a_caminho)


def test_posto_inalcancavel_vira_distancia_de_penalidade():
    assert distancia_valida(INVALID_DOUBLE_VALUE) == DISTANCIA_INALCANCAVEL_M
    assert distancia_valida(None) == DISTANCIA_INALCANCAVEL_M


def test_distancia_muito_pequena_vira_um_metro():
    assert distancia_valida(0.3) == 1.0
    assert distancia_valida(250.0) == 250.0


def test_com_postos_vazios_o_mais_perto_ganha():
    escolhido = escolher_posto([situacao(POSTO_A, 800.0), situacao(POSTO_B, 300.0)])
    assert escolhido == POSTO_B


def test_posto_com_fila_perde_para_um_mais_longe_e_vazio():
    lotado_e_perto = situacao(POSTO_A, 100.0, ocupados=5, a_caminho=3)
    vazio_e_longe = situacao(POSTO_B, 900.0)
    assert escolher_posto([lotado_e_perto, vazio_e_longe]) == POSTO_B


def test_fila_so_penaliza_acima_da_capacidade():
    sem_fila = situacao(POSTO_A, 500.0, ocupados=3, a_caminho=2)
    com_fila = situacao(POSTO_A, 500.0, ocupados=3, a_caminho=3)
    assert pontuar(sem_fila) - pontuar(com_fila) == 2.0 * 10.0


def test_pontuacao_segue_a_formula_do_relatorio():
    # 1000 * 1/500 + 50 * 2/5 - 2 * 0 = 2 + 20
    assert pontuar(situacao(POSTO_A, 500.0, ocupados=3)) == 22.0


def test_empate_fica_com_o_primeiro_posto():
    assert escolher_posto([situacao(POSTO_A, 400.0), situacao(POSTO_B, 400.0)]) == POSTO_A


def test_posto_inalcancavel_nao_e_escolhido():
    inalcancavel = situacao(POSTO_A, distancia_valida(INVALID_DOUBLE_VALUE))
    alcancavel = situacao(POSTO_B, 1500.0)
    assert escolher_posto([inalcancavel, alcancavel]) == POSTO_B
