# Elo v2

Gerado por `scripts/elo2.py` (etapas) e `scripts/elo2_final.py` (ajuste bayesiano, momento, modelo final). Segue `docs/decisoes-do-modelo.md`.
Régua: log loss (menor é melhor) nos jogos da Série A, cada temporada de 2016–2025 prevista só com o passado. Mercado (odds de fechamento): 0.9980.

## Etapas (cada uma escolhida em 2012–2015 e testada em 2016–2025)

| etapa                                                     |   ajuste 2012–15 |   teste 2016–25 |   vence a etapa 0 em |
|:----------------------------------------------------------|-----------------:|----------------:|---------------------:|
| 0. Elo atual (só Série A)                                 |           1.0151 |          1.0206 |                    0 |
| 1. Valores da literatura (K=20, mando 100, regressão 20%) |           1.016  |          1.0208 |                    6 |
| 2. Série A + Série B num só Elo                           |           1.0148 |          1.0205 |                    6 |
| 3. + copas, internacionais e estaduais com peso           |           1.0136 |          1.0205 |                    5 |
| 4. + margem com contexto (gols decisivos, expulsões)      |           1.0138 |          1.0207 |                    4 |
| 5. + mando da liga por ano, por clube e por estádio       |           1.0144 |          1.0231 |                    3 |

Escolhas da grade:

- A+B: escolhido {"K": 6, "reg": 0.2, "novo_B": 0, "pesos": {"Série A": 1.0, "Série B": 1.0, "Copa do Brasil": 0.0, "Libertadores": 0.0, "Sul-Americana": 0.0, "Paulista": 0.0, "Carioca": 0.0, "Gaúcho": 0.0, "Mineiro": 0.0, "Copa do Nordeste": 0.0}} (ajuste 1.0148)
- peso por competição: escolhido {"pesos": {"Série A": 1.0, "Série B": 1.0, "Copa do Brasil": 1.0, "Libertadores": 0, "Sul-Americana": 0, "Paulista": 0.25, "Carioca": 0.25, "Gaúcho": 0.25, "Mineiro": 0.25, "Copa do Nordeste": 1.0}} (ajuste 1.0136)
- margem com contexto: escolhido {"pesos": {"Série A": 1.0, "Série B": 1.0, "Copa do Brasil": 1.0, "Libertadores": 0, "Sul-Americana": 0, "Paulista": 0.25, "Carioca": 0.25, "Gaúcho": 0.25, "Mineiro": 0.25, "Copa do Nordeste": 1.0}, "w_amplia": 0.75, "w_decidido": 0.5, "lambda_vermelho": 0} (ajuste 1.0138)
- mando: escolhido {"pesos": {"Série A": 1.0, "Série B": 1.0, "Copa do Brasil": 1.0, "Libertadores": 0, "Sul-Americana": 0, "Paulista": 0.25, "Carioca": 0.25, "Gaúcho": 0.25, "Mineiro": 0.25, "Copa do Nordeste": 1.0}, "k_mando": 2.0, "f_estadio": 1.0} (ajuste 1.0144)

Regra de adoção: uma peça só fica se melhorar o período de ajuste. A margem com contexto (etapa 4) e o mando por clube e
estádio (etapa 5) não melhoraram, e o mando por clube piorou o teste com clareza; os dois ficam de fora.

## Ajuste fino bayesiano

Palpites iniciais (priors): K perto de 20, como na literatura; regressão perto de 22%, como no estudo da virada de temporada.
Os dados de 2008–2015 corrigem os palpites (650 amostras após o aquecimento):

| parâmetro                | palpite inicial        |   média |   faixa 90% (de) |   faixa 90% (até) |
|:-------------------------|:-----------------------|--------:|-----------------:|------------------:|
| K                        | 20 (literatura)        |  10.903 |            6.872 |            15.595 |
| regressão na virada      | 22% (estudo da virada) |   0.185 |            0.038 |             0.367 |
| peso das copas nacionais | 0 a 1                  |   0.973 |            0.192 |             1.463 |
| peso dos estaduais       | 0 a 1                  |   1.008 |            0.522 |             1.448 |

## Comparação final

| modelo                              |   teste 2016–25 |   jogos com clube vindo da B |   demais |
|:------------------------------------|----------------:|-----------------------------:|---------:|
| Elo atual (só Série A)              |          1.0206 |                       1.0214 |   1.0201 |
| Elo v2, grade (A+B+copas+estaduais) |          1.0205 |                       1.0247 |   1.0181 |
| Elo v2, bayesiano                   |          1.0193 |                       1.0214 |   1.0181 |
| Elo v2 bayesiano + momento (K=16)   |          1.0193 |                       1.0219 |   1.0177 |

Elo de momento: o melhor K rápido foi 16, com coeficiente -1.322 na camada de placar; não melhora o teste o bastante e fica só como indicador de fase, fora da simulação.

## O que isso quer dizer

- Todas as variações ficam a poucos milésimos umas das outras (o ruído do teste é de cerca de ±0,0008). O Elo extrai dos placares
  praticamente tudo o que dá; a diferença para o mercado vem de informação que não está nos placares (escalação, lesões, notícias).
- O ganho do Elo v2 é de explicação, não de acerto: ele põe Série A, Série B, copas e estaduais na mesma escala, e o promovido
  chega com a força que mostrou na B.
- Pesos: a Copa do Brasil conta quase como a liga. O peso dos estaduais é incerto (a grade escolheu 25%, o bayesiano
  ficou perto de 1 com faixa larga): os dados não conseguem cravá-lo. Libertadores e Sul-Americana ficaram fora porque
  os rivais estrangeiros quase não reaparecem para calibrar o rating.
- A regressão na virada escolhida pelos dados (cerca de 18%) bate com o estudo da virada de temporada (cerca de 22%).
