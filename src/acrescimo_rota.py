"""Mede quanto a rota de cada veículo aumenta ao desviar para recarregar.

Análise offline: usa só a rede viária e as rotas geradas, sem rodar o SUMO.
Para cada veículo, compara o menor caminho origem -> destino com o menor
caminho origem -> posto -> destino (Dijkstra), escolhendo o posto que dá o
menor percurso total. Como o grupo crítico já nasce abaixo do limiar de
recarga, o desvio é aproximado a partir do início da viagem.

Uso:
    python src/acrescimo_rota.py
"""

import statistics

import lxml.etree as ET
import networkx as nx
import pandas as pd

import config


def carregar_grafo(arquivo_rede):
    """Grafo dirigido de ruas: o peso de cada ligação é o comprimento da rua de destino."""
    comprimento = {}
    for _, elemento in ET.iterparse(str(arquivo_rede), events=("end",), tag="edge"):
        faixas = elemento.findall("lane")
        if elemento.attrib.get("function") != "internal" and faixas:
            comprimento[elemento.attrib["id"]] = float(faixas[0].attrib["length"])
        elemento.clear()

    grafo = nx.DiGraph()
    for _, elemento in ET.iterparse(str(arquivo_rede), events=("end",), tag="connection"):
        origem, destino = elemento.attrib.get("from"), elemento.attrib.get("to")
        if origem in comprimento and destino in comprimento:
            peso = comprimento[destino]
            if grafo.has_edge(origem, destino):
                peso = min(grafo[origem][destino]["weight"], peso)
            grafo.add_edge(origem, destino, weight=peso)
        elemento.clear()

    return comprimento, grafo


def carregar_viagens(arquivo_rotas):
    """Lista de (id, tipo, rua de origem, rua de destino) de cada veículo."""
    viagens = []
    for _, elemento in ET.iterparse(str(arquivo_rotas), events=("end",), tag="vehicle"):
        rota = elemento.find("route")
        if rota is not None:
            ruas = rota.attrib["edges"].split()
            viagens.append((elemento.attrib["id"], elemento.attrib.get("type"), ruas[0], ruas[-1]))
        elemento.clear()
    return viagens


def melhor_desvio(origem, destino, postos, ate_posto, da_saida, comprimento):
    """(distância total, posto) do desvio mais curto, ou None se nenhum posto é alcançável."""
    melhor = None
    for posto in postos:
        ida = ate_posto[posto.id].get(origem)
        volta = da_saida[posto.id].get(destino)
        if ida is None or volta is None:
            continue
        total = (comprimento.get(origem, 0.0) + ida) + (comprimento.get(posto.saida, 0.0) + volta)
        if melhor is None or total < melhor[0]:
            melhor = (total, posto.id)
    return melhor


def resumir(n_postos, linhas):
    pct = [linha["acrescimo_pct"] for linha in linhas]
    metros = [linha["acrescimo_m"] for linha in linhas]
    return {
        "P": n_postos,
        "n_veiculos": len(linhas),
        "acrescimo_medio_pct": statistics.mean(pct),
        "acrescimo_mediano_pct": statistics.median(pct),
        "acrescimo_p90_pct": sorted(pct)[int(0.9 * len(pct))],
        "acrescimo_medio_m": statistics.mean(metros),
        "acrescimo_mediano_m": statistics.median(metros),
    }


def main():
    print("Carregando a rede viária...")
    comprimento, grafo = carregar_grafo(config.ARQUIVO_REDE)
    viagens = carregar_viagens(config.ARQUIVO_ROTAS)
    print(f"{len(comprimento)} ruas, {grafo.number_of_edges()} ligações, {len(viagens)} veículos")

    grafo_invertido = grafo.reverse(copy=True)
    ate_posto, da_saida = {}, {}
    for posto in config.BANCO_POSTOS:
        ate_posto[posto.id] = (
            nx.single_source_dijkstra_path_length(grafo_invertido, posto.edge, weight="weight")
            if posto.edge in grafo_invertido else {}
        )
        da_saida[posto.id] = (
            nx.single_source_dijkstra_path_length(grafo, posto.saida, weight="weight")
            if posto.saida in grafo else {}
        )

    resumo, detalhe = [], {}
    for n_postos in config.QUANTIDADES_DE_POSTOS:
        postos = config.BANCO_POSTOS[:n_postos]
        linhas = []
        for veiculo, tipo, origem, destino in viagens:
            try:
                direta = comprimento.get(origem, 0.0) + nx.dijkstra_path_length(
                    grafo, origem, destino, weight="weight"
                )
            except nx.NetworkXNoPath:
                continue
            desvio = melhor_desvio(origem, destino, postos, ate_posto, da_saida, comprimento)
            if direta <= 0 or desvio is None:
                continue

            com_desvio, posto = desvio
            acrescimo = com_desvio - direta
            linhas.append({
                "veiculo": veiculo,
                "tipo": tipo,
                "dist_direta_m": round(direta, 1),
                "dist_com_desvio_m": round(com_desvio, 1),
                "posto_escolhido": posto,
                "acrescimo_m": round(acrescimo, 1),
                "acrescimo_pct": round(acrescimo / direta * 100.0, 2),
            })

        detalhe[n_postos] = linhas
        resumo.append(resumir(n_postos, linhas))
        print(f"P={n_postos:2d}  acréscimo médio {resumo[-1]['acrescimo_medio_pct']:6.2f}%  "
              f"mediano {resumo[-1]['acrescimo_mediano_pct']:6.2f}%")

    config.PASTA_ANALISE.mkdir(exist_ok=True)
    pd.DataFrame(resumo).to_csv(config.PASTA_ANALISE / "tabela_acrescimo_rota.csv", index=False)
    maior = max(config.QUANTIDADES_DE_POSTOS)
    pd.DataFrame(detalhe[maior]).to_csv(
        config.PASTA_ANALISE / f"detalhe_acrescimo_rota_P{maior}.csv", index=False
    )
    print(f"Tabelas salvas em {config.PASTA_ANALISE}")


if __name__ == "__main__":
    main()
