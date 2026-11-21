# Modelo simples x modelo complexo

Gerado por `scripts/modelo_complexo.py`. Jogos da Série A; cada temporada de 2016–2025 prevista com modelos treinados só no passado (desde 2013).

- **Simples:** Elo v2 + força da escalação numa camada de Poisson. Cada peça tem um porquê.
- **Complexo:** gradient boosting (centenas de árvores pequenas em sequência) com 13 informações conhecidas antes do apito.

| modelo         |   log loss |    RPS |   acerto do favorito |   vence o simples em |
|:---------------|-----------:|-------:|---------------------:|---------------------:|
| simples        |     1.0174 | 0.2064 |               0.4974 |                    0 |
| complexo       |     1.0268 | 0.2085 |               0.4971 |                    0 |
| média dos dois |     1.0199 | 0.207  |               0.4968 |                    2 |
| mercado (odds) |     0.998  | 0.2005 |               0.5126 |                  nan |

## O que o modelo complexo usa (temporada 2025)

Quanto o log loss piora quando a informação é embaralhada (maior = mais importante):

| informação                             |   quanto piora sem ela |
|:---------------------------------------|-----------------------:|
| Elo v2 (com mando)                     |                 0.0392 |
| escalação do mandante                  |                 0.0067 |
| escalação do visitante                 |                 0.0057 |
| Elo de momento                         |                 0.0041 |
| descanso do mandante                   |                 0.0013 |
| jogos em 14 dias (mandante)            |                 0.0006 |
| outra competição em 3 dias (mandante)  |                 0.0003 |
| descanso do visitante                  |                 0.0002 |
| outra competição em 3 dias (visitante) |                 0      |
| mandante sem nada em jogo              |                 0      |
| visitante sem nada em jogo             |                 0      |
| jogos em 14 dias (visitante)           |                -0.0002 |
| distância da viagem                    |                -0.005  |

## Leitura

O modelo simples ganha do complexo em todas as temporadas. Com cerca de 4 mil jogos de treino e resultados muito
ruidosos, as árvores aprendem detalhes que não se repetem; o Elo já resume quase toda a informação útil, e a escalação
é a única peça extra que ajuda de verdade. A média dos dois também fica atrás do simples. Fica o simples (Elo v2 +
escalação) como modelo de previsão; o complexo segue no repositório como comparação.
