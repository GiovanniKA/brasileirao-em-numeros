# Simulação do Brasileirão 2026

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até 2026-11-18). 39 jogos restantes, 20.000 simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

| clube         |   pontos_hoje |   jogos_restantes |   pontos_medio | faixa_pontos   | titulo   | top4   | top6   | rebaixamento   |
|:--------------|--------------:|------------------:|---------------:|:---------------|:---------|:-------|:-------|:---------------|
| Flamengo      |            76 |                 4 |           84.1 | 80–88          | 86,6%    | 100,0% | 100,0% | 0%             |
| Palmeiras     |            73 |                 4 |           80.6 | 77–85          | 13,4%    | 100,0% | 100,0% | 0%             |
| Cruzeiro      |            60 |                 4 |           66.3 | 62–70          | 0%       | 97,9%  | 100,0% | 0%             |
| Fluminense    |            57 |                 4 |           63.1 | 59–67          | 0%       | 80,9%  | 99,7%  | 0%             |
| Athletico-PR  |            54 |                 4 |           59.1 | 55–63          | 0%       | 11,0%  | 86,4%  | 0%             |
| Bahia         |            53 |                 4 |           59   | 55–63          | 0%       | 9,5%   | 75,7%  | 0%             |
| Atletico-MG   |            51 |                 3 |           55.7 | 52–60          | 0%       | 0,5%   | 28,8%  | 0%             |
| Santos        |            47 |                 4 |           52.9 | 48–57          | 0%       | <0,1%  | 4,1%   | 0%             |
| Bragantino    |            47 |                 4 |           52.5 | 48–57          | 0%       | 0,1%   | 4,8%   | 0%             |
| Sao Paulo     |            44 |                 4 |           49.4 | 45–54          | 0%       | 0%     | 0,3%   | <0,1%          |
| Vasco         |            44 |                 4 |           49.4 | 45–54          | 0%       | 0%     | 0,3%   | <0,1%          |
| Botafogo-RJ   |            42 |                 4 |           47.8 | 43–52          | 0%       | 0%     | 0%     | 1,1%           |
| Coritiba      |            42 |                 4 |           45.5 | 42–49          | 0%       | 0%     | 0%     | 5,0%           |
| Mirassol      |            41 |                 3 |           44.7 | 41–48          | 0%       | 0%     | 0%     | 17,6%          |
| Internacional |            38 |                 4 |           43.3 | 39–47          | 0%       | 0%     | 0%     | 34,4%          |
| Vitoria       |            38 |                 4 |           42.7 | 39–47          | 0%       | 0%     | 0%     | 39,9%          |
| Corinthians   |            37 |                 4 |           42.4 | 38–47          | 0%       | 0%     | 0%     | 45,2%          |
| Gremio        |            37 |                 4 |           41.9 | 38–46          | 0%       | 0%     | 0%     | 56,8%          |
| Remo          |            29 |                 4 |           33.9 | 30–38          | 0%       | 0%     | 0%     | 100,0%         |
| Chapecoense   |            21 |                 4 |           23.6 | 21–27          | 0%       | 0%     | 0%     | 100,0%         |

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_2026.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
