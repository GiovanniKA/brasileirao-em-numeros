# Brasileirão 2026: o ano e o desempenho do modelo

Fechamento da temporada, com os 380 jogos da Série A e as finais das copas. Gerado a partir de
`scripts/por_rodada.py` (simulação rodada a rodada) e `scripts/avaliacao_temporada.py` (avaliação jogo a jogo).

## Resultado final

| | |
|---|---|
| Campeão | Flamengo, 82 pontos (bicampeão: 2025 e 2026) |
| G4 | Flamengo, Palmeiras (75), Cruzeiro (72), Fluminense (63) |
| Libertadores 2027 | os seis primeiros; Santos (7º) e Grêmio, vice da Copa do Brasil, na pré-Libertadores |
| Rebaixados | Botafogo (43), Internacional (41), Remo (32), Chapecoense (25) |
| Copas | Palmeiras campeão da Libertadores (1 x 0 Estudiantes) e da Copa do Brasil (2 x 1 Grêmio) |

Com o Palmeiras campeão das duas copas e já classificado pela tabela, as vagas extras desceram e a zona da
Libertadores foi até o 7º colocado.

## A temporada rodada a rodada

Para cada rodada, a classificação foi montada só com os jogos já disputados (datas de Brasília) e o resto do campeonato foi simulado
10 mil vezes, com a força de cada clube (Elo) daquela data. Assim se vê o que o modelo sabia em cada momento.

| Rodada | Chance de título: Flamengo | Palmeiras | Chance média de queda dos 4 rebaixados |
|---|---|---|---|
| Antes da 1ª | 27% | 23% | 35% |
| 10ª | 20% | 62% | 42% |
| 19ª (fim do 1º turno) | 25% | 74% | 49% |
| 25ª | 41% | 58% | 58% |
| 30ª | 56% | 44% | 62% |
| 35ª | 99% | 1% | 65% |

- **Título.** O Palmeiras foi o favorito da 8ª à 25ª rodada, com até 81% de chance na 21ª. O Flamengo passou à
  frente na 26ª rodada e não perdeu mais a liderança das chances.
- **Rebaixamento.** O Remo já era o mais provável a cair antes da 1ª rodada, e a Chapecoense, a partir da 5ª.
  Internacional e Botafogo só passaram de 50% de chance na reta final (35ª e 38ª rodadas).
- **Corinthians.** O risco de queda passou de 25% entre a 29ª e a 34ª rodada, com pico de 48% na 33ª; o time terminou em 12º.

### Calibração das chances de queda

Todas as previsões de queda da 5ª à 37ª rodada (um ponto por clube e rodada), agrupadas pela chance prevista:

| Chance prevista | Previsões | Média prevista | Aconteceu |
|---|---|---|---|
| até 5% | 291 | 0,8% | 6,5% |
| 5% a 20% | 165 | 12% | 15% |
| 20% a 50% | 116 | 33% | 14% |
| 50% a 80% | 41 | 65% | 63% |
| 80% a 95% | 13 | 87% | 100% |
| acima de 95% | 34 | 99% | 100% |

As faixas de cima ficaram bem calibradas. Os erros se concentraram em clubes considerados seguros cedo demais
(Botafogo e Internacional) e na faixa intermediária, em que o modelo exagerou o risco.

## Desempenho jogo a jogo

Previsão de vitória, empate e derrota de cada jogo, com o Elo de antes da partida (sem informação do futuro).
Perda logarítmica e Brier: quanto menor, melhor. Um palpite de 1/3 para cada resultado dá perda de 1,099.

| Versão | Jogos | Perda logarítmica | Brier | Favorito venceu |
|---|---|---|---|---|
| Mercado (odds de fechamento) | 341 | 0,975 | 0,581 | 54% |
| Média modelo + mercado | 341 | 0,983 | 0,586 | 53% |
| Modelo (Elo v2) | 341 | 0,996 | 0,595 | 52% |
| Palpite pelas médias históricas | 341 | 1,050 | 0,633 | 48% |

- O modelo ficou próximo do mercado no 1º turno (0,998 contra 0,991) e se afastou no 2º (0,993 contra 0,956),
  quando rodízio de elenco e desfalques pesaram mais. O Elo só vê placares; o mercado conhece a escalação.
- Na simulação final, feita em 30/11, a combinação mais provável para o rebaixamento (13%) foi a que aconteceu.

## Limites

- Os parâmetros da camada de placar são os de hoje; na simulação por rodada, isso traz uma pequena informação do
  futuro, sem efeito relevante nas conclusões.
- A Libertadores aparece na simulação por rodada como a zona até o 6º, porque a vaga real dependeu das finais das
  copas, que ainda não tinham sido disputadas.
- Detalhes da avaliação: [avaliacao_2026.md](avaliacao_2026.md). Rebaixamento e penalidade: [rebaixado.md](rebaixado.md).
  Simulação final: [ultima_rodada.md](ultima_rodada.md).
