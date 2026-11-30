# Elo do Brasileirão

Gerado por `scripts/elo.py`. Ratings em escala 1500, sempre **pré-jogo** (só jogos anteriores entram no cálculo).

## Modelo

- **Elo:** K = 8 × multiplicador de margem (1 / 1,5 / (11+saldo)/8), mando = 97 pontos, regressão de 33% à média entre temporadas, clube que entra na Série A começa em 1470.
- **Parâmetros escolhidos** só com 2006–2015 (2003–05 aquecem os ratings), por log loss.
- **Probabilidades:** gols do mandante ~ Poisson(exp(0.384 + 1.258·Δ)), do visitante ~ Poisson(exp(-0.006 + -1.119·Δ)), Δ = diferença de Elo / 400; empates inflados por 0.06.

## Validação 2016–2025 (walk-forward, uma temporada por vez)

Média das 10 temporadas (menor é melhor em log loss e RPS):

| Modelo | Log loss | RPS | Acerto do favorito |
|---|---|---|---|
| Taxas históricas (casa/empate/fora) | 1.0544 | 0.2189 | – |
| **Elo** | **1.0207** | **0.2076** | 49.3% |
| Mercado (odds médias de fechamento) | 0.9979 | 0.2005 | 51.3% |

Por temporada:

|   temporada |   logloss_taxas |   logloss_elo |   logloss_mercado |
|------------:|----------------:|--------------:|------------------:|
|        2016 |          1.0155 |        0.9984 |            0.9712 |
|        2017 |          1.0856 |        1.0739 |            1.0654 |
|        2018 |          1.0124 |        0.9797 |            0.9381 |
|        2019 |          1.0521 |        0.9844 |            0.9649 |
|        2020 |          1.0746 |        1.0419 |            1.0273 |
|        2021 |          1.0664 |        1.039  |            1.013  |
|        2022 |          1.0793 |        1.0314 |            1.0145 |
|        2023 |          1.0627 |        1.0362 |            1.0156 |
|        2024 |          1.0577 |        1.0242 |            0.9866 |
|        2025 |          1.0376 |        0.9982 |            0.9829 |

As odds de fechamento já incorporam escalação, desfalques e notícias até o apito; o Elo só sabe placares. Ficar perto delas é o teto realista para um modelo só de resultados.

![Calibração](img/elo_calibracao.png)

## Ratings atuais (clubes de 2026, após 2026-11-29)

|    | clube         |   elo |
|---:|:--------------|------:|
|  1 | Flamengo      |  1641 |
|  2 | Palmeiras     |  1613 |
|  3 | Cruzeiro      |  1568 |
|  4 | Fluminense    |  1549 |
|  5 | Bahia         |  1521 |
|  6 | Botafogo-RJ   |  1505 |
|  7 | Atletico-MG   |  1504 |
|  8 | Mirassol      |  1502 |
|  9 | Santos        |  1500 |
| 10 | Sao Paulo     |  1498 |
| 11 | Athletico-PR  |  1496 |
| 12 | Corinthians   |  1495 |
| 13 | Bragantino    |  1494 |
| 14 | Vasco         |  1491 |
| 15 | Gremio        |  1478 |
| 16 | Internacional |  1477 |
| 17 | Coritiba      |  1467 |
| 18 | Vitoria       |  1463 |
| 19 | Remo          |  1437 |
| 20 | Chapecoense   |  1404 |

![Trajetória](img/elo_trajetoria.png)

## Limites

Sem elenco, lesões, técnico ou calendário (Libertadores, Copa do Brasil). Punições do STJD não entram. Clube promovido entra com valor fixo, sem olhar a Série B.
