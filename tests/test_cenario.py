import config
from cenario import comprimento_da_faixa, fim_do_posto, trocar_tipos_de_veiculo, xml_dos_postos
from estrategia import Posto

REDE = """
<lane id="rua#1_0" index="0" speed="13.89" length="40.00" shape="0,0 40,0"/>
<lane id="beco_0" index="0" speed="8.33" length="12.50" shape="0,0 12,0"/>
"""


def test_le_o_comprimento_da_faixa_na_rede():
    assert comprimento_da_faixa(REDE, "rua#1") == 40.0
    assert comprimento_da_faixa(REDE, "nao_existe") is None


def test_posto_nao_ultrapassa_o_fim_da_rua():
    assert fim_do_posto(40.0) == 16.0
    assert fim_do_posto(12.5) == 10.5
    assert fim_do_posto(None) == 16.0


def test_xml_tem_estacionamento_e_carregador_para_cada_posto():
    postos = [Posto("park_0", "rua#1", "s", 5), Posto("park_1", "beco", "s", 5)]
    xml = xml_dos_postos(postos, REDE)

    assert xml.count("<parkingArea ") == 2
    assert xml.count("<chargingStation ") == 2
    assert 'endPos="10.5"' in xml
    assert 'power="500000" efficiency="0.95"' in xml


def test_tipos_de_veiculo_sao_sorteados_entre_os_modelos_eletricos():
    rotas = '<vehicle id="0" type="DEFAULT_VEHTYPE"/>\n' * 300
    trocado = trocar_tipos_de_veiculo(rotas, seed=42)

    assert "DEFAULT_VEHTYPE" not in trocado
    assert all(f'type="{tipo}"' in trocado for tipo in config.TIPOS_EV)
    assert trocado == trocar_tipos_de_veiculo(rotas, seed=42)


def test_banco_tem_18_postos_com_ids_unicos():
    ids = [posto.id for posto in config.BANCO_POSTOS]
    assert len(ids) == 18
    assert len(set(ids)) == 18
    assert max(config.QUANTIDADES_DE_POSTOS) == len(config.BANCO_POSTOS)
