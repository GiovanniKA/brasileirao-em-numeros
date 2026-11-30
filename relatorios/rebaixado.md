# Time já rebaixado rende menos? (teste de 26/11/2026)

Pergunta: o Remo, já rebaixado, recebe o Corinthians na última rodada. O modelo dava jogo equilibrado (Remo 38%,
empate 29%, Corinthians 33%), porque o mando de campo (97 pontos de Elo) anulava a diferença de força (96 pontos).

Método (scripts/rebaixado.py): todos os jogos da Série A de 2006 a 2025. Antes de cada jogo, vê pela tabela se o clube
já estava matematicamente rebaixado. Compara o resultado (1 vitória, 0,5 empate, 0 derrota) com o que o Elo esperava.

| Grupo (6 últimas rodadas) | Jogos | Esperado pelo Elo | Real |
|---|---|---|---|
| Já rebaixado | 99 | 0,35 | 0,22 |
| Na zona, ainda vivo | 399 | 0,42 | 0,46 |

- Os mesmos times que caem já rendiam abaixo do Elo antes de cair (−0,09), porque o Elo demora a perceber quem piorou.
- A comparação justa usa os times da zona que ainda podiam escapar: eles melhoram no fim (+0,12 em relação ao que
  rendiam antes); os que já caíram não melhoram. Diferença: −0,14 (faixa de 90%: −0,21 a −0,08).
- Valor para o modelo: tirar 160 pontos de Elo de quem já caiu, só na chance do jogo. Testado temporada por temporada
  sem olhar a própria temporada, a previsão desses jogos melhora (perda logarítmica de 0,846 para 0,764). O valor
  fica entre 150 e 180 em todos os recortes.
- Efeito: Remo x Corinthians passa a Remo 15%, empate 24%, Corinthians 61%. O risco de queda do Corinthians cai de
  20,5% para cerca de 14%.

Entrou em scripts/simular.py (vale também para quem cai no meio de um cenário), scripts/prever.py e na simulação à
mão do painel.
