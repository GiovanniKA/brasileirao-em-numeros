# Variações do Elo

Gerado por `scripts/experimentos_elo.py`. Teste walk-forward 2016–2025; parâmetros novos escolhidos em 2012–2015.

| modelo                            |   log loss |    RPS |   vence o Elo atual |
|:----------------------------------|-----------:|-------:|--------------------:|
| Elo atual                         |     1.0207 | 0.2076 |                   0 |
| K ×2 nos 15 primeiros jogos       |     1.0212 | 0.2077 |                   4 |
| Mando variável                    |     1.0207 | 0.2076 |                   7 |
| Odds na atualização (w=0.25, K=8) |     1.0202 | 0.2074 |                   6 |
| Tudo junto                        |     1.0202 | 0.2074 |                   6 |
| Mercado (odds)                    |     0.9979 | 0.2005 |                 nan |

## Log

- K inicial: melhor em 2012–2015 boost=1 nos primeiros 15 jogos (log loss 1.0147 contra 1.0153 sem)
- Mando medido nas 2 temporadas anteriores: 2012: 88, 2014: 87, 2016: 102, 2018: 82, 2020: 104, 2022: 70, 2024: 64, 2026: 85
- Odds na atualização: por peso [(0.25, 1.0156), (0.5, 1.0165), (0.75, 1.0176), (1.0, 1.0191)]; escolhido w=0.25, K=8
