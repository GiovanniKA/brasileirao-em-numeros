# Simulação do Brasileirão 2026

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até 2026-11-22T22:30). 24 jogos restantes, 20.000 simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

| clube         |   pontos_hoje |   jogos_restantes |   pontos_medio | faixa_pontos   | titulo   | top4   | top6   | rebaixamento   |
|:--------------|--------------:|------------------:|---------------:|:---------------|:---------|:-------|:-------|:---------------|
| Flamengo      |            80 |                 2 |           84.6 | 82–86          | 100,0%   | 100,0% | 100,0% | 0%             |
| Palmeiras     |            74 |                 2 |           78.5 | 75–80          | 0%       | 100,0% | 100,0% | 0%             |
| Cruzeiro      |            66 |                 2 |           69.1 | 66–72          | 0%       | 100,0% | 100,0% | 0%             |
| Fluminense    |            63 |                 2 |           66   | 63–69          | 0%       | 99,1%  | 100,0% | 0%             |
| Athletico-PR  |            57 |                 2 |           59.9 | 57–63          | 0%       | 0,9%   | 98,7%  | 0%             |
| Bahia         |            54 |                 2 |           56.8 | 54–60          | 0%       | 0%     | 48,4%  | 0%             |
| Atletico-MG   |            51 |                 3 |           55.5 | 52–60          | 0%       | 0%     | 36,0%  | 0%             |
| Santos        |            50 |                 3 |           54.8 | 51–59          | 0%       | 0%     | 15,4%  | 0%             |
| Bragantino    |            50 |                 2 |           52.4 | 50–56          | 0%       | 0%     | 1,5%   | 0%             |
| Vasco         |            47 |                 2 |           49.9 | 47–53          | 0%       | 0%     | 0%     | 0%             |
| Sao Paulo     |            44 |                 3 |           48   | 45–51          | 0%       | 0%     | 0%     | <0,1%          |
| Coritiba      |            45 |                 2 |           46.3 | 45–49          | 0%       | 0%     | 0%     | <0,1%          |
| Botafogo-RJ   |            42 |                 3 |           46.3 | 43–51          | 0%       | 0%     | 0%     | 3,1%           |
| Vitoria       |            41 |                 3 |           44.2 | 41–48          | 0%       | 0%     | 0%     | 17,0%          |
| Corinthians   |            40 |                 3 |           44   | 41–47          | 0%       | 0%     | 0%     | 22,1%          |
| Mirassol      |            41 |                 2 |           43.6 | 41–47          | 0%       | 0%     | 0%     | 36,7%          |
| Internacional |            38 |                 3 |           42.2 | 39–45          | 0%       | 0%     | 0%     | 55,5%          |
| Gremio        |            38 |                 3 |           41.8 | 38–45          | 0%       | 0%     | 0%     | 65,7%          |
| Remo          |            32 |                 2 |           34.1 | 32–38          | 0%       | 0%     | 0%     | 100,0%         |
| Chapecoense   |            21 |                 2 |           21.9 | 21–24          | 0%       | 0%     | 0%     | 100,0%         |

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_2026.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
