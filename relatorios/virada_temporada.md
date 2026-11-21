# Virada de temporada

Gerado por `scripts/virada_temporada.py`. Base para decidir quanto o Elo deve "esquecer" de uma temporada para a outra, e por quê.

![Persistência](img/virada_temporada.png)

## 1. Quanto se repete

363 pares de temporadas seguidas na Série A (2003–2025). Correlação do aproveitamento entre um ano e o seguinte: **0.38**.
Inclinação: **0.47 ± 0.12**. Ou seja, de cada 10 pontos percentuais que um clube estava acima da média, cerca de 5 continuam no ano seguinte
e 5 somem. Na linguagem do Elo, isso é uma regressão à média de **53%** na virada (o Elo atual usa 33%, escolhido pelo teste).

### Quanto disso é sorte

Mesmo com a força constante, 38 jogos têm acaso: o desvio do aproveitamento só por sorte é de cerca de 6.9 pontos percentuais,
contra 10.9 de diferença típica entre clubes. Então só 60% da diferença de aproveitamento numa temporada é força; o resto é sorte,
que naturalmente não se repete. Descontando a sorte, a força que passa de um ano para o outro é **0.78**, isto é, uma perda real de **22%**
na virada. Esse é o número comparável à regressão do Elo (33%), porque o Elo já filtra parte da sorte ao acumular jogos.

## 2. Por época

| época     |   pares | persistência   | esquecer na virada   |
|:----------|--------:|:---------------|:---------------------|
| 2003–2009 |     108 | 0.45 ± 0.20    | 55%                  |
| 2010–2017 |     112 | 0.39 ± 0.22    | 61%                  |
| 2018–2025 |     112 | 0.59 ± 0.21    | 41%                  |

Faixas que se sobrepõem indicam que a diferença entre épocas pode ser acaso.

## 3. Continuidade do elenco (2013–2025)

Continuidade = fatia dos minutos da temporada seguinte jogada por quem já estava no clube. Mediana: 56%.

| grupo                              |   pares | persistência   | esquecer na virada   |
|:-----------------------------------|--------:|:---------------|:---------------------|
| manteve a base (≥ 56% dos minutos) |     104 | 0.47 ± 0.22    | 53%                  |
| trocou muito (< 56%)               |     104 | 0.54 ± 0.25    | 46%                  |

Em modelo contínuo, cada 10 pontos percentuais a mais de continuidade mudam a persistência em +0.02 ± 0.07.
A faixa inclui zero: manter a base não aparece como fator de repetição nesses dados.

## 4. Palmeiras, Flamengo e Corinthians

| clube       |   pares | continuidade média   | aproveitamento médio   | variação média ano a ano   |
|:------------|--------:|:---------------------|:-----------------------|:---------------------------|
| Palmeiras   |      11 | 65%                  | 58.9%                  | 10.9 p.p.                  |
| Flamengo    |      13 | 60%                  | 55.9%                  | 8.3 p.p.                   |
| Corinthians |      13 | 56%                  | 51.5%                  | 11.5 p.p.                  |
