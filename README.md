# Recarga de veículos elétricos em Ouro Preto

Simulador de tráfego que decide, em tempo real, para qual posto de recarga cada veículo elétrico deve ir quando a bateria está acabando. Ele roda sobre a malha viária real de Ouro Preto (OpenStreetMap), usando o [SUMO](https://eclipse.dev/sumo/) controlado por Python via TraCI.

Projeto de Iniciação Científica no Departamento de Computação da UFOP, financiado pelo CNPq e orientado pelo Prof. Daniel Ludovico Guidoni. O relatório completo está em [`docs/relatorio_ic.pdf`](docs/relatorio_ic.pdf).

## O problema

O jeito mais simples é mandar todo veículo para o posto mais próximo. Só que isso forma fila nos postos populares e deixa outros vazios. A pergunta da pesquisa: **dado um conjunto de postos instalados, como cada veículo deve escolher onde recarregar, e como o número de postos afeta a demanda elétrica da frota?**

## Como funciona

1. **Frota.** São cerca de 1000 veículos elétricos (Renault Zoe, VW ID.3 e Tesla Model S) com rotas aleatórias geradas pelo SUMO.
2. **Bateria.** Uma fração **D%** da frota nasce com carga crítica (10–25%), e o resto com carga confortável (60–90%).
3. **Monitoramento.** A cada 10 passos, o gestor confere a bateria de cada veículo. Ao chegar a **30%**, o veículo é desviado.
4. **Estratégia balanced.** Cada posto ativo recebe uma pontuação, e o veículo vai para o de maior pontuação:

   ```
   score = α · 1/distância + β · vagas_livres/capacidade − γ · tempo_de_fila
   ```

   Os pesos são α = 1000, β = 50 e γ = 2. A distância é a real pela rede viária. A fila só pesa quando os carros estacionados mais os que estão a caminho passam da capacidade do posto.
5. **Recarga.** O veículo para no posto pelo tempo de recarga a 500 kW, volta à rota e a demanda dos postos é registrada a cada segundo.

Um detalhe que precisou de cuidado: quando não existe caminho até um posto (por exemplo, por causa de ruas de mão única), o SUMO devolve um valor negativo em vez de lançar um erro. Sem tratamento, o posto parecia estar a 1 metro e ganhava a pontuação máxima. Agora ele é penalizado como se estivesse a 5 km (veja `distancia_valida` em [`src/estrategia.py`](src/estrategia.py)).

## Experimento

São **125 simulações**: 5 quantidades de postos ativos (P = 3, 5, 8, 12, 18) × 5 níveis de demanda (D = 5, 10, 15, 20, 30%) × 5 sementes. Os postos ativos são os P primeiros de um banco de 18 locais candidatos.

## Resultados

Pico médio de demanda elétrica (kW), com a média das 5 sementes:

| D \ P | 3 | 5 | 8 | 12 | 18 |
|---:|---:|---:|---:|---:|---:|
| 5% | 5158 | 5474 | 5474 | 5263 | 5263 |
| 10% | 7895 | 8947 | 9158 | 9263 | 9263 |
| 15% | 7895 | 12737 | 12526 | 12842 | 13368 |
| 20% | 7895 | 13158 | 16211 | 16947 | 17263 |
| 30% | 7895 | 13158 | 20842 | 24105 | 24105 |

- **Com poucos postos, a infraestrutura é o limite.** Com P = 3, o pico trava em 7895 kW, que é o valor de 15 vagas ocupadas × 526 kW.
- **A partir de cerca de 12 postos, quem limita é a demanda.** P = 12 e P = 18 chegam ao mesmo pico (24105 kW com D = 30%), então os postos extras quase não são usados nesse cenário.

![Pico de demanda por número de postos](analise/grafico_pico_demanda.png)

![Mapa de calor do pico de demanda](analise/heatmap_pico.png)

Os outros gráficos (fator de carga, rampa máxima, curva temporal e boxplot) estão em [`analise/`](analise/), e a tabela completa em [`analise/tabela_resumo.csv`](analise/tabela_resumo.csv).

### Acréscimo de rota

Esta é uma análise complementar e offline (Dijkstra na rede viária): ela mede quanto o percurso aumenta quando o veículo desvia para recarregar.

| P | Acréscimo médio | Acréscimo mediano |
|---:|---:|---:|
| 3 | 94,8% | 20,2% |
| 5 | 73,6% | 13,6% |
| 8 | 59,3% | 6,0% |
| 12 | 53,2% | 1,9% |
| 18 | 48,1% | 1,5% |

Com mais postos, o desvio típico fica pequeno. A média continua alta por causa de poucos veículos com viagens curtas, em que qualquer desvio pesa muito em porcentagem.

## Como rodar

Requer Python 3.10+. O SUMO é instalado junto pelo pip (pacote `eclipse-sumo`).

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

```bash
# uma simulação
python src/gestor_bateria.py --seed 42 --demanda 20 --postos 8

# a mesma simulação com a interface gráfica do SUMO
python src/gestor_bateria.py --seed 42 --demanda 20 --postos 8 --gui

# o experimento completo (125 simulações, cerca de 30s cada)
python src/run_simulacoes.py

# só uma parte, por exemplo os cenários com 18 postos
python src/run_simulacoes.py --postos 18

# tabela-resumo e gráficos a partir dos CSVs em resultados/
python src/analisar_resultados.py

# análise de acréscimo de rota
python src/acrescimo_rota.py
```

## Testes

```bash
pytest
```

Os testes cobrem as partes que não dependem do SUMO:
- a estratégia balanced: o posto mais perto ganha, um posto lotado perde para um vazio mais longe, um posto inalcançável é penalizado, e em empate vence o primeiro;
- o sorteio da bateria;
- o cálculo das métricas;
- a geração do arquivo de postos.

Os CSVs em `resultados/` são os originais do relatório. Rodando o código novamente, os cenários com 18 postos saem idênticos, porque foram refeitos com a versão final do código depois da correção do posto `park_16`. Os outros cenários foram gerados antes, com uma versão anterior, e hoje se reproduzem com pequenas diferenças: nos testes, o pico foi o mesmo e o fator de carga variou alguns centésimos.

## Estrutura

```
├── src/
│   ├── config.py               # banco de postos e parâmetros do experimento
│   ├── estrategia.py           # estratégia balanced (sem dependência do SUMO)
│   ├── bateria.py              # carga inicial e tempo de recarga
│   ├── cenario.py              # gera o arquivo de postos e as rotas da frota
│   ├── gestor_bateria.py       # roda uma simulação via TraCI
│   ├── run_simulacoes.py       # roda o experimento completo
│   ├── analisar_resultados.py  # métricas, tabela-resumo e gráficos
│   └── acrescimo_rota.py       # análise offline de acréscimo de rota
├── tests/
├── simulacao/                  # rede de Ouro Preto e configuração do SUMO
├── resultados/                 # 125 CSVs de demanda (um por simulação)
├── analise/                    # tabelas e gráficos
└── docs/relatorio_ic.pdf
```

## Limitações e próximos passos

- Os 18 locais candidatos foram escolhidos manualmente, e não por um algoritmo de otimização.
- As rotas são aleatórias (`randomTrips`), e não os padrões reais de origem e destino da cidade.
- A bateria é conferida a cada 10 passos, então o desvio pode atrasar alguns segundos.
- Os resultados valem para Ouro Preto; outras cidades podem se comportar de outro jeito.

Próximos passos:
- escolher automaticamente a localização dos postos;
- medir o acréscimo de rota dentro da própria simulação;
- comparar a estratégia balanced com a do posto mais próximo;
- testar em outras cidades.
