# Panorama do Brasileirão 2003–2026

Gerado por `scripts/panorama.py` a partir de `data/brasileirao.db`. Série A, pontos corridos.

**Limites dos dados:** a classificação é calculada pelos placares e não aplica punições do STJD (ex.: 2013). Em 2026 os eventos de gol estão incompletos (cerca de 56% dos gols têm autor) e não há arena nem técnico. Escalações só existem a partir de 2024.


## 1. Tendências do campeonato

![Média de gols por jogo](img/gols_por_jogo.png)

O campeonato ficou mais travado: média de **2.84** gols por jogo em 2003–2009 contra **2.38** em 2015–2025. O piso foi 2018 (2.18); 2026 está em 2.65, a maior média desde 2009.

![Resultados por mando (% dos jogos)](img/resultados.png)

O mandante vence **49%** dos jogos e o visitante **24%**. Em 2020 (sem público, pandemia) a vitória em casa caiu para 45%, mas 2017 já tinha sido mais baixo (44%), então a torcida explica só parte do efeito.

## 2. Campeões e equilíbrio

| clube       |   titulos | anos                   |
|:------------|----------:|:-----------------------|
| Palmeiras   |         4 | 2016, 2018, 2022, 2023 |
| Flamengo    |         4 | 2009, 2019, 2020, 2025 |
| Corinthians |         4 | 2005, 2011, 2015, 2017 |
| Sao Paulo   |         3 | 2006, 2007, 2008       |
| Cruzeiro    |         3 | 2003, 2013, 2014       |
| Fluminense  |         2 | 2010, 2012             |
| Santos      |         1 | 2004                   |
| Botafogo-RJ |         1 | 2024                   |
| Atletico-MG |         1 | 2021                   |

![Aproveitamento do campeão (%) — eixo começa em 50](img/aproveitamento_campeao.png)

Maior folga do campeão: 2019 (16 pontos). Menor: 2020 (1). Aproveitamento médio do campeão: 67.5%; o recorde é 2019 (78.9%).

## 3. Clubes

**Tabela histórica 2003–2025** (15 primeiros, pontos somados):

| clube         |   temporadas |   jogos |   pontos |   aproveitamento |   saldo |   g4 |
|:--------------|-------------:|--------:|---------:|-----------------:|--------:|-----:|
| Sao Paulo     |           23 |     894 |     1434 |             53.5 |     290 |   10 |
| Flamengo      |           23 |     894 |     1432 |             53.4 |     277 |   11 |
| Internacional |           22 |     856 |     1328 |             51.7 |     193 |    7 |
| Palmeiras     |           21 |     810 |     1326 |             54.6 |     297 |   12 |
| Corinthians   |           22 |     856 |     1310 |             51   |     171 |    7 |
| Fluminense    |           23 |     894 |     1289 |             48.1 |      71 |    5 |
| Santos        |           22 |     856 |     1284 |             50   |     191 |    7 |
| Atletico-MG   |           22 |     855 |     1275 |             49.7 |     145 |    6 |
| Gremio        |           21 |     814 |     1227 |             50.2 |     176 |   10 |
| Cruzeiro      |           20 |     780 |     1199 |             51.2 |     189 |    7 |
| Athletico-PR  |           21 |     818 |     1158 |             47.2 |      61 |    2 |
| Botafogo-RJ   |           20 |     772 |     1073 |             46.3 |      45 |    2 |
| Vasco         |           18 |     704 |      905 |             42.9 |    -113 |    1 |
| Goias         |           15 |     590 |      769 |             43.4 |     -50 |    1 |
| Coritiba      |           15 |     590 |      718 |             40.6 |     -94 |    1 |

**Quem mais depende do mando** (2015–2025, clubes com 5+ temporadas):

| clube         |   aprov_casa |   aprov_fora |   diferenca |
|:--------------|-------------:|-------------:|------------:|
| Bahia         |         58.8 |         27   |        31.8 |
| Athletico-PR  |         62.5 |         31.6 |        30.9 |
| Santos        |         64   |         33.7 |        30.3 |
| Internacional |         66.1 |         36.3 |        29.8 |
| Gremio        |         64.4 |         37   |        27.4 |
| Botafogo-RJ   |         55.2 |         40.7 |        14.5 |
| Vitoria       |         44.9 |         31.2 |        13.7 |
| Atletico-GO   |         40.4 |         31.6 |         8.8 |

## 4. Jogadores e gols

**Artilharia acumulada** (apelidos curtos como "Souza" e "Alex" podem juntar jogadores diferentes; falta um ID de atleta):

| atleta                         |   gols |   penaltis | periodo   |
|:-------------------------------|-------:|-----------:|:----------|
| Fred                           |    174 |         27 | 2004–2022 |
| Diego Souza                    |    132 |         18 | 2004–2021 |
| Souza                          |    123 |          9 | 2003–2025 |
| Gabriel Barbosa                |    114 |         26 | 2014–2026 |
| Wellington Paulista            |    109 |         26 | 2006–2023 |
| Paulo Baier                    |    105 |         19 | 2003–2014 |
| Alecsandro                     |    101 |          6 | 2003–2019 |
| Borges                         |     99 |          5 | 2005–2016 |
| Pedro                          |     96 |         11 | 2017–2026 |
| Rafael Moura                   |     95 |         12 | 2004–2020 |
| Alex                           |     94 |         16 | 2003–2022 |
| Luís Fabiano                   |     85 |         11 | 2003–2017 |
| Robinho                        |     84 |          9 | 2003–2017 |
| Washington Stecanela Cerqueira |     82 |         15 | 2004–2010 |
| Leandro                        |     82 |          3 | 2003–2018 |

![Quando saem os gols (% do total, 2003–2025)](img/gols_por_minuto.png)

O segundo tempo concentra **56%** dos gols. Pênaltis eram 5.9% dos gols em 2003–2007 e passaram a 9.7% em 2021–2025 (efeito provável do VAR, adotado em 2019).

## 5. Disciplina

![Cartões por jogo](img/cartoes.png)

Média de 4.8 amarelos e 0.32 vermelhos por jogo no período.

## 6. Temporada 2026 (até a rodada 35)

|   posicao | clube         |   jogos |   pontos |   vitorias |   empates |   derrotas |   saldo |   aproveitamento |
|----------:|:--------------|--------:|---------:|-----------:|----------:|-----------:|--------:|-----------------:|
|         1 | Flamengo      |      35 |       79 |         24 |         7 |          4 |      43 |             75.2 |
|         2 | Palmeiras     |      35 |       73 |         21 |        10 |          4 |      38 |             69.5 |
|         3 | Cruzeiro      |      35 |       63 |         19 |         6 |         10 |       8 |             60   |
|         4 | Fluminense    |      35 |       60 |         17 |         9 |          9 |      14 |             57.1 |
|         5 | Athletico-PR  |      35 |       54 |         15 |         9 |         11 |       7 |             51.4 |
|         6 | Bahia         |      35 |       54 |         14 |        12 |          9 |       5 |             51.4 |
|         7 | Atletico-MG   |      35 |       51 |         14 |         9 |         12 |       4 |             48.6 |
|         8 | Santos        |      35 |       50 |         13 |        11 |         11 |       2 |             47.6 |
|         9 | Bragantino    |      35 |       47 |         13 |         8 |         14 |       4 |             44.8 |
|        10 | Vasco         |      35 |       47 |         13 |         8 |         14 |      -4 |             44.8 |
|        11 | Sao Paulo     |      35 |       44 |         12 |         8 |         15 |      -1 |             41.9 |
|        12 | Botafogo-RJ   |      35 |       42 |         11 |         9 |         15 |     -11 |             40   |
|        13 | Coritiba      |      35 |       42 |         11 |         9 |         15 |     -12 |             40   |
|        14 | Vitoria       |      35 |       41 |         11 |         8 |         16 |     -15 |             39   |
|        15 | Mirassol      |      35 |       41 |         10 |        11 |         14 |      -9 |             39   |
|        16 | Corinthians   |      35 |       40 |         10 |        10 |         15 |      -2 |             38.1 |
|        17 | Internacional |      35 |       38 |          9 |        11 |         15 |      -5 |             36.2 |
|        18 | Gremio        |      35 |       38 |          9 |        11 |         15 |      -9 |             36.2 |
|        19 | Remo          |      35 |       32 |          7 |        11 |         17 |     -18 |             30.5 |
|        20 | Chapecoense   |      35 |       21 |          4 |         9 |         22 |     -39 |             20   |
