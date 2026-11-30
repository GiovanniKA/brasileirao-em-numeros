# Escalação provável e fator de dificuldade

Gerado por `scripts/dificuldade.py`. Dificuldade de um jogo para um clube = 100 × (1 − pontos esperados ÷ 3), com o modelo Elo v2 + escalação provável + desgaste. Decomposição, em pontos de dificuldade: `parte_rival_e_mando` = quanto o rival e o local mudam a dificuldade em relação a um jogo entre iguais (negativo = rival mais fraco); `parte_escalacao` = efeito das escalações previstas dos dois lados (positivo = o clube deve vir mais fraco que o rival); `parte_desgaste` = efeito dos jogos nos últimos 14 dias.

## 1. Escalação provável

Índice de escalação: soma, sobre os titulares, da fatia de minutos que cada um jogou nos 10 jogos anteriores (11 seria os 11 titulares com todos os minutos dos últimos 10 jogos; a média é perto de 6; mais baixo = rodízio ou desfalques). O modelo prevê o índice dias antes, só com calendário e tabela.

| situação                                                |   índice médio |
|:--------------------------------------------------------|---------------:|
| jogo normal                                             |           6    |
| mata-mata de Libertadores/Copa/Sula em até 10 dias      |           5.8  |
| Libertadores em até 10 dias                             |           5.2  |
| 3 dias ou menos até outra competição                    |           5.34 |
| sem chance de título nem de G6 nem de cair (reta final) |           6.75 |

Acerto do modelo nas temporadas de teste: erro médio de 0.95 pontos de índice, contra 1.11 sem modelo (R² médio 0.29). Rodízio depende muito de decisões que o calendário não mostra (lesões, suspensões, escolha do técnico), então a previsão acerta a direção mais do que o tamanho.

## 2. Previsão de jogos com a escalação provável

| modelo                                 | quando dá para usar   |   log loss |
|:---------------------------------------|:----------------------|-----------:|
| Elo v2                                 | a qualquer momento    |     1.0191 |
| Elo v2 + escalação provável + desgaste | dias antes            |     1.0193 |
| Elo v2 + escalação real                | ~1h antes             |     1.0174 |
| mercado (odds de fechamento)           | ~na hora              |     0.998  |

## 3. Quem tem a reta final mais difícil (2026)

`dificuldade média` dos jogos que faltam (0 = vitória certa, 100 = derrota certa).

|   posicao | clube         |   pontos |   jogos |   dificuldade_media |   pontos_esperados |
|----------:|:--------------|---------:|--------:|--------------------:|-------------------:|
|         1 | Flamengo      |       81 |       1 |                 9.9 |                2.7 |
|         2 | Palmeiras     |       74 |       1 |                24.3 |                2.3 |
|         3 | Cruzeiro      |       69 |       1 |                30.9 |                2.1 |
|         4 | Fluminense    |       63 |       1 |                59   |                1.2 |
|         5 | Athletico-PR  |       57 |       1 |                43.4 |                1.7 |
|         6 | Bahia         |       57 |       1 |                40.1 |                1.8 |
|         7 | Santos        |       53 |       1 |                41.3 |                1.8 |
|         8 | Atletico-MG   |       52 |       1 |                68.8 |                0.9 |
|         9 | Bragantino    |       50 |       1 |                50.6 |                1.5 |
|        10 | Vasco         |       50 |       1 |                35.9 |                1.9 |
|        11 | Sao Paulo     |       48 |       1 |                65.8 |                1   |
|        12 | Coritiba      |       46 |       1 |                82.2 |                0.5 |
|        13 | Vitoria       |       44 |       1 |                72.5 |                0.8 |
|        14 | Corinthians   |       44 |       1 |                51.4 |                1.5 |
|        15 | Mirassol      |       44 |       1 |                65.9 |                1   |
|        16 | Botafogo-RJ   |       43 |       1 |                67.7 |                1   |
|        17 | Internacional |       41 |       1 |                76.8 |                0.7 |
|        18 | Gremio        |       41 |       1 |                43.3 |                1.7 |
|        19 | Remo          |       32 |       1 |                58.2 |                1.3 |
|        20 | Chapecoense   |       24 |       1 |                93.3 |                0.2 |

### Jogos que faltam do Palmeiras

| data       | adversario   | local   |   dificuldade |   parte_rival_e_mando |   parte_escalacao |   parte_desgaste |   escalacao_prevista |
|:-----------|:-------------|:--------|--------------:|----------------------:|------------------:|-----------------:|---------------------:|
| 2026-12-02 | Coritiba     | casa    |          24.3 |                   -33 |               2.5 |             -0.4 |                  5.1 |

### Jogos que faltam do Flamengo

| data       | adversario   | local   |   dificuldade |   parte_rival_e_mando |   parte_escalacao |   parte_desgaste |   escalacao_prevista |
|:-----------|:-------------|:--------|--------------:|----------------------:|------------------:|-----------------:|---------------------:|
| 2026-12-02 | Chapecoense  | casa    |           9.9 |                 -42.7 |              -2.6 |                0 |                    7 |

### Jogos que faltam do Corinthians

| data       | adversario   | local   |   dificuldade |   parte_rival_e_mando |   parte_escalacao |   parte_desgaste |   escalacao_prevista |
|:-----------|:-------------|:--------|--------------:|----------------------:|------------------:|-----------------:|---------------------:|
| 2026-12-02 | Remo         | fora    |          51.4 |                  -1.1 |              -1.7 |             -0.5 |                  6.2 |

## 4. Calendário explica a tabela?

Correlação entre a dificuldade média enfrentada na temporada e os pontos: -0.82. A dificuldade inclui a força do próprio clube
(o rival é mais "difícil" para um time fraco), então ela é, antes de tudo, um retrato da força de cada um.
Pontos acima do esperado pela dificuldade de cada jogo, 2016–2025:

**Mais acima do esperado:**

|   temporada | clube         |   posicao |   pts |   esperado |   acima_do_esperado |
|------------:|:--------------|----------:|------:|-----------:|--------------------:|
|        2016 | Palmeiras     |         1 |    80 |       58.4 |                21.6 |
|        2019 | Flamengo      |         1 |    90 |       69.8 |                20.2 |
|        2025 | Mirassol      |         4 |    67 |       47.8 |                19.2 |
|        2024 | Botafogo-RJ   |         1 |    79 |       60.7 |                18.3 |
|        2022 | Internacional |         2 |    73 |       55.8 |                17.2 |
|        2021 | Atletico-MG   |         1 |    81 |       64.3 |                16.7 |
|        2016 | Flamengo      |         3 |    71 |       54.8 |                16.2 |
|        2018 | Palmeiras     |         1 |    80 |       64.9 |                15.1 |

**Mais abaixo:**

|   temporada | clube       |   posicao |   pts |   esperado |   acima_do_esperado |
|------------:|:------------|----------:|------:|-----------:|--------------------:|
|        2021 | Chapecoense |        20 |    15 |       37.8 |               -22.8 |
|        2023 | America-MG  |        20 |    24 |       45.5 |               -21.5 |
|        2025 | Sport       |        20 |    17 |       37.2 |               -20.2 |
|        2019 | Avai        |        20 |    20 |       38.4 |               -18.4 |
|        2022 | Ceara       |        17 |    37 |       54.2 |               -17.2 |

### Palmeiras, Flamengo e Corinthians, 2016–2025

| clube       |   temporadas |   dificuldade_media |   acima_do_esperado_por_ano |
|:------------|-------------:|--------------------:|----------------------------:|
| Corinthians |           10 |                50.1 |                        -1.6 |
| Flamengo    |           10 |                42.8 |                         5.5 |
| Palmeiras   |           10 |                43.2 |                         7.3 |
