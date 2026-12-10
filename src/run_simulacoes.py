"""Roda o experimento: uma simulação para cada combinação de postos, demanda e semente.

Uso:
    python src/run_simulacoes.py                 # as 125 simulações
    python src/run_simulacoes.py --postos 18     # só os cenários com 18 postos
    python src/run_simulacoes.py --postos 8 --demandas 20 --sementes 42
"""

import argparse
import itertools

import config
from cenario import gerar_rotas
from gestor_bateria import simular


def nome_do_resultado(n_postos, demanda_pct, seed):
    return f"P{n_postos}_D{demanda_pct}_S{seed}_energia.csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--postos", type=int, nargs="+", default=config.QUANTIDADES_DE_POSTOS)
    parser.add_argument("--demandas", type=int, nargs="+", default=config.DEMANDAS_PCT)
    parser.add_argument("--sementes", type=int, nargs="+", default=config.SEMENTES)
    args = parser.parse_args()

    config.PASTA_RESULTADOS.mkdir(exist_ok=True)
    total = len(args.postos) * len(args.demandas) * len(args.sementes)
    falhas = []

    rodada = 0
    for n_postos, seed in itertools.product(args.postos, args.sementes):
        gerar_rotas(seed)
        for demanda in args.demandas:
            rodada += 1
            nome = nome_do_resultado(n_postos, demanda, seed)
            print(f"[{rodada}/{total}] P={n_postos} D={demanda}% seed={seed}")
            try:
                simular(seed, demanda, n_postos, config.PASTA_RESULTADOS / nome)
            except Exception as erro:
                print(f"  falhou: {erro}")
                falhas.append(nome)

    print(f"\n{total - len(falhas)} de {total} simulações concluídas em {config.PASTA_RESULTADOS}")
    if falhas:
        print("Falharam:", ", ".join(falhas))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
