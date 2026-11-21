# Simulação do Brasileirão 2026

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até 2026-11-20T00:30). 30 jogos restantes, 20.000 simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

| clube         |   pontos_hoje |   jogos_restantes |   pontos_medio | faixa_pontos   | titulo   | top4   | top6   | rebaixamento   |
|:--------------|--------------:|------------------:|---------------:|:---------------|:---------|:-------|:-------|:---------------|
| Flamengo      |            79 |                 3 |           84.7 | 82–88          | 98,4%    | 100,0% | 100,0% | 0%             |
| Palmeiras     |            73 |                 3 |           79.1 | 76–82          | 1,6%     | 100,0% | 100,0% | 0%             |
| Cruzeiro      |            63 |                 3 |           68   | 64–72          | 0%       | 100,0% | 100,0% | 0%             |
| Fluminense    |            60 |                 3 |           65   | 61–69          | 0%       | 96,5%  | 100,0% | 0%             |
| Bahia         |            54 |                 3 |           58.9 | 55–63          | 0%       | 1,4%   | 75,8%  | 0%             |
| Athletico-PR  |            54 |                 3 |           58.8 | 55–63          | 0%       | 2,1%   | 86,0%  | 0%             |
| Atletico-MG   |            51 |                 3 |           55.4 | 52–60          | 0%       | <0,1%  | 25,8%  | 0%             |
| Santos        |            50 |                 3 |           54.8 | 51–59          | 0%       | 0%     | 11,0%  | 0%             |
| Vasco         |            47 |                 3 |           51.1 | 48–54          | 0%       | 0%     | 0,7%   | 0%             |
| Bragantino    |            47 |                 3 |           51   | 48–54          | 0%       | 0%     | 0,6%   | 0%             |
| Sao Paulo     |            44 |                 3 |           48   | 45–51          | 0%       | 0%     | 0%     | <0,1%          |
| Botafogo-RJ   |            42 |                 3 |           46.3 | 43–51          | 0%       | 0%     | 0%     | 1,9%           |
| Mirassol      |            41 |                 3 |           44.4 | 41–48          | 0%       | 0%     | 0%     | 24,1%          |
| Vitoria       |            41 |                 3 |           44.2 | 41–48          | 0%       | 0%     | 0%     | 17,2%          |
| Corinthians   |            40 |                 3 |           44   | 41–47          | 0%       | 0%     | 0%     | 21,5%          |
| Coritiba      |            42 |                 3 |           43.9 | 42–48          | 0%       | 0%     | 0%     | 12,6%          |
| Internacional |            38 |                 3 |           42.3 | 39–45          | 0%       | 0%     | 0%     | 55,8%          |
| Gremio        |            38 |                 3 |           41.8 | 38–45          | 0%       | 0%     | 0%     | 66,9%          |
| Remo          |            32 |                 3 |           34.9 | 32–39          | 0%       | 0%     | 0%     | 100,0%         |
| Chapecoense   |            21 |                 3 |           22.8 | 21–26          | 0%       | 0%     | 0%     | 100,0%         |

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_2026.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
