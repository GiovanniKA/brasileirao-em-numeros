# Panorama do Brasileirão 2003–2026

Gerado por `scripts/panorama.py` a partir de `data/brasileirao.db`. Série A, pontos corridos.

**Limites dos dados:** a classificação é calculada pelos placares, com os pontos dados ou tirados pelo STJD (ex.: 2013); o aproveitamento é só o de campo. Em 2026 os eventos de gol estão incompletos (cerca de 56% dos gols têm autor) e não há arena nem técnico. Escalações só existem a partir de 2024.


## 1. Tendências do campeonato

![Média de gols por jogo](img/gols_por_jogo.png)

O campeonato ficou mais travado: média de **2.84** gols por jogo em 2003–2009 contra **2.38** em 2015–2025. O piso foi 2018 (2.18); 2026 está em 2.66, a maior média desde 2009.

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
| Flamengo      |           23 |     894 |     1428 |             53.4 |     277 |   11 |
| Internacional |           22 |     856 |     1330 |             51.7 |     193 |    7 |
| Palmeiras     |           21 |     810 |     1326 |             54.6 |     297 |   12 |
| Corinthians   |           22 |     856 |     1312 |             51   |     171 |    7 |
| Fluminense    |           23 |     894 |     1291 |             48.1 |      71 |    5 |
| Santos        |           22 |     856 |     1284 |             50   |     191 |    7 |
| Atletico-MG   |           22 |     855 |     1275 |             49.7 |     145 |    6 |
| Gremio        |           21 |     814 |     1227 |             50.2 |     176 |   10 |
| Cruzeiro      |           20 |     780 |     1199 |             51.2 |     189 |    7 |
| Athletico-PR  |           21 |     818 |     1158 |             47.2 |      62 |    2 |
| Botafogo-RJ   |           20 |     772 |     1073 |             46.3 |      45 |    2 |
| Vasco         |           18 |     704 |      907 |             42.9 |    -113 |    1 |
| Goias         |           15 |     590 |      769 |             43.4 |     -50 |    1 |
| Coritiba      |           15 |     590 |      718 |             40.6 |     -94 |    0 |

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

## 6. Temporada 2026 (até a rodada 38)

|   posicao | clube         |   jogos |   pontos |   vitorias |   empates |   derrotas |   saldo |   aproveitamento |
|----------:|:--------------|--------:|---------:|-----------:|----------:|-----------:|--------:|-----------------:|
|         1 | Flamengo      |      38 |       82 |         24 |        10 |          4 |      43 |             71.9 |
|         2 | Palmeiras     |      38 |       75 |         21 |        12 |          5 |      35 |             65.8 |
|         3 | Cruzeiro      |      38 |       72 |         22 |         6 |         10 |      11 |             63.2 |
|         4 | Fluminense    |      38 |       63 |         18 |         9 |         11 |      13 |             55.3 |
|         5 | Bahia         |      38 |       60 |         16 |        12 |         10 |       6 |             52.6 |
|         6 | Athletico-PR  |      38 |       58 |         16 |        10 |         12 |       6 |             50.9 |
|         7 | Santos        |      38 |       56 |         15 |        11 |         12 |       5 |             49.1 |
|         8 | Bragantino    |      38 |       53 |         15 |         8 |         15 |       5 |             46.5 |
|         9 | Vasco         |      38 |       53 |         15 |         8 |         15 |       0 |             46.5 |
|        10 | Atletico-MG   |      38 |       52 |         14 |        10 |         14 |       1 |             45.6 |
|        11 | Sao Paulo     |      38 |       49 |         13 |        10 |         15 |       1 |             43   |
|        12 | Corinthians   |      38 |       47 |         12 |        11 |         15 |       3 |             41.2 |
|        13 | Coritiba      |      38 |       47 |         12 |        11 |         15 |     -11 |             41.2 |
|        14 | Vitoria       |      38 |       44 |         12 |         8 |         18 |     -16 |             38.6 |
|        15 | Mirassol      |      38 |       44 |         11 |        11 |         16 |      -8 |             38.6 |
|        16 | Gremio        |      38 |       44 |         11 |        11 |         16 |      -8 |             38.6 |
|        17 | Botafogo-RJ   |      38 |       43 |         11 |        10 |         17 |     -16 |             37.7 |
|        18 | Internacional |      38 |       41 |         10 |        11 |         17 |      -8 |             36   |
|        19 | Remo          |      38 |       32 |          7 |        11 |         20 |     -25 |             28.1 |
|        20 | Chapecoense   |      38 |       25 |          5 |        10 |         23 |     -37 |             21.9 |
