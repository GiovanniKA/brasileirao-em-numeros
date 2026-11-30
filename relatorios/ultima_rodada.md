# Rodada final do Brasileirão 2026 (simulação de 30/11/2026)

Rodada 38 em 02/12, todos os jogos no mesmo horário. Final da Copa do Brasil (Grêmio x Palmeiras) em 06/12.
O Palmeiras é campeão da Libertadores (1 x 0 no Estudiantes, 28/11). Já definidos: Flamengo campeão; Palmeiras,
Cruzeiro e Fluminense no G4; Athletico-PR e Bahia na Libertadores; Remo e Chapecoense rebaixados.

## Como foi feita (scripts/ultima_rodada.py)

- 200.000 cenários. Os jogos são simultâneos, então cada um é sorteado à parte (margem de sorteio abaixo de 0,1 ponto).
- Número principal: média do nosso modelo com o mercado de apostas. Nas rodadas 30 a 37 o mercado previu melhor
  (perda logarítmica 0,99 contra 1,06 do modelo), principalmente quando um time poupa titulares.
- Faixa: menor e maior valor entre seis versões (combinado, só modelo, só mercado, modelo sem a penalidade de
  rebaixado, modelo com mando de campo 60 e 130).

## Rebaixamento (2 vagas)

| Clube | Pontos | Chance de cair | Faixa |
|---|---|---|---|
| Internacional | 41 | 78% | 69% a 89% |
| Grêmio | 41 | 61% | 54% a 66% |
| Botafogo | 43 | 49% | 40% a 53% |
| Mirassol | 44 | 13% | 9% a 16% |

Os três jogos que decidem: Cruzeiro x Internacional, Grêmio x Mirassol e Santos x Botafogo.

- **Grêmio:** só escapa se vencer. Empate ou derrota = rebaixado em todas as combinações.
- **Internacional:** só escapa se vencer o Cruzeiro e o Botafogo não vencer o Santos. Se o Botafogo vencer, ainda
  escapa se o Grêmio também vencer (aí cai o Mirassol em quase todos os casos). Empate = rebaixado sempre.
- **Botafogo:** vencendo, está salvo. Sem vencer, cai se o Grêmio ou o Internacional vencer.
- **Mirassol:** só corre risco se perder para o Grêmio e o Botafogo ou o Internacional vencer. Aí a vaga pode
  sair no saldo de gols contra o próprio Grêmio, mais ou menos meio a meio.
- **Corinthians:** salvo, com 44 pontos e saldo bem melhor que o dos rivais (chance de cair abaixo de 0,1%).

A combinação mais provável (13%): Cruzeiro, Grêmio e Santos vencem, e caem Internacional e Botafogo.

## Libertadores

O Palmeiras é campeão da Libertadores e já está no G4, então a vaga dele desce para a tabela. O 7º colocado vai
sempre à pré-Libertadores. O 8º só vai se o Grêmio cair (o Grêmio, finalista da Copa do Brasil, tem vaga garantida
se ficar na Série A).

| Clube | Pontos | Chance de Libertadores | Faixa |
|---|---|---|---|
| Santos | 53 | 83% | 82% a 86% |
| Grêmio | 41 | 39% (= chance de não cair) | 35% a 46% |
| Atlético-MG | 52 | 33% | 27% a 42% |
| Bragantino | 50 | 23% | 19% a 26% |
| Vasco | 50 | 22% | 21% a 23% |

Athletico-PR e Bahia (57) já estão garantidos; a dúvida entre eles é só quem vai direto à fase de grupos.

## Onde modelo e mercado discordam

- Palmeiras x Coritiba: modelo dá 73% para o Palmeiras, mercado 39%. O Palmeiras não disputa mais nada no
  Brasileirão e joga a final da Copa do Brasil 4 dias depois.
- Cruzeiro x Internacional: modelo 62% Cruzeiro, mercado 38%. O Cruzeiro já está garantido no G4; o Internacional
  luta contra a queda. É a maior fonte de dúvida do rebaixamento (Internacional cai: 69% pelo mercado, 87% pelo modelo).

## Limites

- Desempate além de vitórias, saldo e gols pró (confronto direto, cartões, sorteio) não é simulado; afeta muito pouco.
- O modelo não sabe escalações; por isso o mercado entrou na conta principal.
