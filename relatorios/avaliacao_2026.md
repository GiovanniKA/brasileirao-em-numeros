# Como o modelo foi em 2026

Gerado por scripts/avaliacao_temporada.py. Perda logarítmica e Brier: menor é melhor; chutar 1/3 em tudo dá perda de 1,099.

| versao    | recorte        |   jogos |   perda_log |   brier |   acerto_favorito |
|:----------|:---------------|--------:|------------:|--------:|------------------:|
| Modelo    | jogos com odds |     341 |       0.996 |   0.595 |             0.516 |
| Mercado   | jogos com odds |     341 |       0.975 |   0.581 |             0.543 |
| Combinado | jogos com odds |     341 |       0.983 |   0.586 |             0.531 |
| Ingênuo   | jogos com odds |     341 |       1.05  |   0.633 |             0.484 |
| Modelo    | todos os jogos |     380 |       1.001 |   0.599 |             0.518 |
| Modelo    | 1º turno       |     190 |       0.998 |   0.598 |             0.511 |
| Modelo    | 2º turno       |     151 |       0.993 |   0.593 |             0.523 |
| Mercado   | 1º turno       |     190 |       0.991 |   0.592 |             0.521 |
| Mercado   | 2º turno       |     151 |       0.956 |   0.568 |             0.57  |

## Calibração do modelo (vitória do mandante)

| faixa       |   jogos |   previsto |   aconteceu |
|:------------|--------:|-----------:|------------:|
| (0.0, 0.2]  |       3 |      0.178 |       0.333 |
| (0.2, 0.35] |      44 |      0.298 |       0.182 |
| (0.35, 0.5] |     189 |      0.436 |       0.45  |
| (0.5, 0.65] |     115 |      0.561 |       0.617 |
| (0.65, 1.0] |      29 |      0.698 |       0.69  |
