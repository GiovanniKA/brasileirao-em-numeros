# Simulação do Brasileirão 2026

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até 2026-11-29T22:30). 10 jogos restantes, 20.000 simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

| clube         |   pontos_hoje |   jogos_restantes |   pontos_medio | faixa_pontos   | titulo   | top4   | top6   | rebaixamento   |
|:--------------|--------------:|------------------:|---------------:|:---------------|:---------|:-------|:-------|:---------------|
| Flamengo      |            81 |                 1 |           83.9 | 84–84          | 100,0%   | 100,0% | 100,0% | 0%             |
| Palmeiras     |            74 |                 1 |           76.4 | 74–77          | 0%       | 100,0% | 100,0% | 0%             |
| Cruzeiro      |            69 |                 1 |           71.1 | 69–72          | 0%       | 100,0% | 100,0% | 0%             |
| Fluminense    |            63 |                 1 |           64.3 | 63–66          | 0%       | 100,0% | 100,0% | 0%             |
| Bahia         |            57 |                 1 |           58.8 | 57–60          | 0%       | 0%     | 100,0% | 0%             |
| Athletico-PR  |            57 |                 1 |           58.7 | 57–60          | 0%       | 0%     | 100,0% | 0%             |
| Santos        |            53 |                 1 |           54.8 | 53–56          | 0%       | 0%     | 0%     | 0%             |
| Atletico-MG   |            52 |                 1 |           53   | 52–55          | 0%       | 0%     | 0%     | 0%             |
| Vasco         |            50 |                 1 |           51.9 | 50–53          | 0%       | 0%     | 0%     | 0%             |
| Bragantino    |            50 |                 1 |           51.4 | 50–53          | 0%       | 0%     | 0%     | 0%             |
| Sao Paulo     |            48 |                 1 |           49   | 48–51          | 0%       | 0%     | 0%     | 0%             |
| Coritiba      |            46 |                 1 |           46.4 | 46–49          | 0%       | 0%     | 0%     | 0%             |
| Corinthians   |            44 |                 1 |           46   | 44–47          | 0%       | 0%     | 0%     | 0%             |
| Mirassol      |            44 |                 1 |           45   | 44–47          | 0%       | 0%     | 0%     | 9,6%           |
| Vitoria       |            44 |                 1 |           44.8 | 44–47          | 0%       | 0%     | 0%     | 0%             |
| Botafogo-RJ   |            43 |                 1 |           43.9 | 43–46          | 0%       | 0%     | 0%     | 43,8%          |
| Gremio        |            41 |                 1 |           42.7 | 41–44          | 0%       | 0%     | 0%     | 60,0%          |
| Internacional |            41 |                 1 |           41.7 | 41–44          | 0%       | 0%     | 0%     | 86,7%          |
| Remo          |            32 |                 1 |           32.8 | 32–35          | 0%       | 0%     | 0%     | 100,0%         |
| Chapecoense   |            24 |                 1 |           24.1 | 24–24          | 0%       | 0%     | 0%     | 100,0%         |

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_2026.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
