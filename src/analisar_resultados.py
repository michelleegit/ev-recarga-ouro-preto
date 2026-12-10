"""Junta os 125 CSVs de demanda, calcula as métricas e gera a tabela-resumo e os gráficos.

Uso:
    python src/analisar_resultados.py
"""

import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config

PADRAO_DO_NOME = re.compile(r"P(\d+)_D(\d+)_S(\d+)_energia\.csv")
LIMIAR_DO_PICO = 0.8  # fração do pico usada para medir a duração do pico
CENARIO_EXEMPLO = "P8_D20_S42_energia.csv"
DEMANDA_DO_BOXPLOT = 20

plt.rcParams.update({
    "figure.figsize": (12, 7),
    "font.size": 12,
    "axes.grid": True,
    "grid.alpha": 0.3,
})


def metricas_do_cenario(demanda):
    """Métricas de uma simulação a partir da série passo, carros_carregando, demanda_kw."""
    kw = demanda["demanda_kw"]
    pico = kw.max()
    media = kw.mean()
    return {
        "pico_kw": pico,
        "media_kw": media,
        "fator_carga": media / pico if pico > 0 else 0,
        "rampa_max": kw.diff().abs().max() * 60,  # kW/s -> kW/min
        "pico_carros": demanda["carros_carregando"].max(),
        "duracao_pico_s": (kw >= LIMIAR_DO_PICO * pico).sum(),
    }


def carregar_metricas(pasta):
    registros = []
    for arquivo in sorted(pasta.iterdir()):
        nome = PADRAO_DO_NOME.fullmatch(arquivo.name)
        if not nome:
            continue
        p, d, seed = map(int, nome.groups())
        registros.append({"P": p, "D": d, "Seed": seed, **metricas_do_cenario(pd.read_csv(arquivo))})
    return pd.DataFrame(registros)


def resumir(metricas):
    """Média (e desvio do pico) das sementes para cada combinação de P e D."""
    return metricas.groupby(["P", "D"]).agg(
        pico_kw_media=("pico_kw", "mean"),
        pico_kw_std=("pico_kw", "std"),
        fator_carga_media=("fator_carga", "mean"),
        rampa_max_media=("rampa_max", "mean"),
        pico_carros_media=("pico_carros", "mean"),
        duracao_pico_media=("duracao_pico_s", "mean"),
    ).reset_index()


def _cores(quantidade, inicio=0.1, fim=0.9):
    return plt.cm.viridis(np.linspace(inicio, fim, quantidade))


def grafico_por_postos(resumo, coluna, rotulo_y, titulo, arquivo, marcador,
                       com_desvio=False, limite_y=None):
    demandas = sorted(resumo["D"].unique())
    fig, ax = plt.subplots()
    for cor, d in zip(_cores(len(demandas)), demandas):
        linha = resumo[resumo["D"] == d]
        ax.plot(linha["P"], linha[coluna], marcador, color=cor,
                label=f"D={d}%", linewidth=2, markersize=8)
        if com_desvio:
            ax.fill_between(linha["P"],
                            linha[coluna] - linha["pico_kw_std"],
                            linha[coluna] + linha["pico_kw_std"],
                            alpha=0.15, color=cor)
    ax.set_xlabel("Quantidade de Postos (P)")
    ax.set_ylabel(rotulo_y)
    ax.set_title(titulo)
    ax.legend(title="Demanda Simultânea")
    if limite_y:
        ax.set_ylim(*limite_y)
    _salvar(fig, arquivo)


def mapa_de_calor(resumo, arquivo):
    tabela = resumo.pivot(index="D", columns="P", values="pico_kw_media")
    valores = tabela.values
    fig, ax = plt.subplots(figsize=(10, 6))
    imagem = ax.imshow(valores, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(tabela.columns)), tabela.columns)
    ax.set_yticks(range(len(tabela.index)), [f"{d}%" for d in tabela.index])
    ax.set_xlabel("Quantidade de Postos (P)")
    ax.set_ylabel("Demanda Simultânea (D)")
    ax.set_title("Mapa de Calor: Pico de Demanda (kW)")
    for i, j in np.ndindex(valores.shape):
        cor = "white" if valores[i, j] > valores.max() * 0.6 else "black"
        ax.text(j, i, f"{valores[i, j]:.0f}", ha="center", va="center", fontsize=10, color=cor)
    plt.colorbar(imagem, label="kW")
    _salvar(fig, arquivo)


def curva_temporal(demanda, titulo, arquivo):
    minutos = demanda["passo"] / 60.0
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

    ax1.plot(minutos, demanda["carros_carregando"], color="#2196F3", linewidth=1)
    ax1.fill_between(minutos, demanda["carros_carregando"], alpha=0.3, color="#2196F3")
    ax1.set_ylabel("Carros Carregando")
    ax1.set_title(titulo)

    ax2.plot(minutos, demanda["demanda_kw"], color="#FF5722", linewidth=1)
    ax2.fill_between(minutos, demanda["demanda_kw"], alpha=0.3, color="#FF5722")
    ax2.set_xlabel("Tempo (minutos)")
    ax2.set_ylabel("Demanda Elétrica (kW)")
    _salvar(fig, arquivo)


def boxplot_do_pico(metricas, demanda_pct, arquivo):
    dados = metricas[metricas["D"] == demanda_pct]
    postos = sorted(dados["P"].unique())
    fig, ax = plt.subplots()
    caixas = ax.boxplot([dados[dados["P"] == p]["pico_kw"].values for p in postos],
                        tick_labels=[str(p) for p in postos], patch_artist=True)
    for caixa, cor in zip(caixas["boxes"], _cores(len(postos), 0.2, 0.8)):
        caixa.set_facecolor(cor)
        caixa.set_alpha(0.7)
    ax.set_xlabel("Quantidade de Postos (P)")
    ax.set_ylabel("Pico de Demanda (kW)")
    ax.set_title(f"Distribuição do Pico de Demanda por Qtd. de Postos (D={demanda_pct}%)")
    _salvar(fig, arquivo)


def _salvar(fig, arquivo):
    fig.tight_layout()
    fig.savefig(arquivo, dpi=150)
    plt.close(fig)


def main():
    saida = config.PASTA_ANALISE
    saida.mkdir(exist_ok=True)

    metricas = carregar_metricas(config.PASTA_RESULTADOS)
    print(f"{len(metricas)} simulações carregadas")

    resumo = resumir(metricas)
    resumo.to_csv(saida / "tabela_resumo.csv", index=False)
    print(resumo.to_string(index=False))

    grafico_por_postos(resumo, "pico_kw_media", "Pico de Demanda Elétrica (kW)",
                       "Pico de Demanda vs Infraestrutura de Recarga",
                       saida / "grafico_pico_demanda.png", "o-", com_desvio=True)
    grafico_por_postos(resumo, "fator_carga_media", "Fator de Carga (média/pico)",
                       "Fator de Carga: Eficiência de Utilização dos Postos",
                       saida / "grafico_fator_carga.png", "s-", limite_y=(0, 1))
    grafico_por_postos(resumo, "rampa_max_media", "Rampa Máxima (kW/min)",
                       "Rampa Máxima de Demanda: Estresse na Rede Elétrica",
                       saida / "grafico_rampa_maxima.png", "^-")
    mapa_de_calor(resumo, saida / "heatmap_pico.png")

    exemplo = config.PASTA_RESULTADOS / CENARIO_EXEMPLO
    if exemplo.exists():
        curva_temporal(pd.read_csv(exemplo), "Cenário Exemplo: P=8, D=20%, Seed=42",
                       saida / "curva_temporal_exemplo.png")

    boxplot_do_pico(metricas, DEMANDA_DO_BOXPLOT, saida / f"boxplot_pico_D{DEMANDA_DO_BOXPLOT}.png")
    print(f"\nTabela e gráficos salvos em {saida}")


if __name__ == "__main__":
    main()
