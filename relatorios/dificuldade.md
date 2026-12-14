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

| posicao   | clube   | pontos   | jogos   | dificuldade_media   | pontos_esperados   |
|-----------|---------|----------|---------|---------------------|--------------------|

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
