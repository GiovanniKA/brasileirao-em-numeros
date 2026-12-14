# Simulação do Brasileirão 2026

Gerado por `scripts/simular.py` em cima de `scripts/elo.py` (dados até 2026-12-06T19:00). 0 jogos restantes, 20.000 simulações.

Cada simulação sorteia o placar de cada jogo pelo modelo de Poisson do Elo e atualiza o Elo dentro da própria simulação. Desempate: pontos, vitórias, saldo, gols pró (confronto direto e cartões não entram).

| clube         |   pontos_hoje |   jogos_restantes |   pontos_medio | faixa_pontos   | titulo   | top4   | top6   | rebaixamento   |
|:--------------|--------------:|------------------:|---------------:|:---------------|:---------|:-------|:-------|:---------------|
| Flamengo      |            82 |                 0 |             82 | 82–82          | 100,0%   | 100,0% | 100,0% | 0%             |
| Palmeiras     |            75 |                 0 |             75 | 75–75          | 0%       | 100,0% | 100,0% | 0%             |
| Cruzeiro      |            72 |                 0 |             72 | 72–72          | 0%       | 100,0% | 100,0% | 0%             |
| Fluminense    |            63 |                 0 |             63 | 63–63          | 0%       | 100,0% | 100,0% | 0%             |
| Bahia         |            60 |                 0 |             60 | 60–60          | 0%       | 0%     | 100,0% | 0%             |
| Athletico-PR  |            58 |                 0 |             58 | 58–58          | 0%       | 0%     | 100,0% | 0%             |
| Santos        |            56 |                 0 |             56 | 56–56          | 0%       | 0%     | 0%     | 0%             |
| Bragantino    |            53 |                 0 |             53 | 53–53          | 0%       | 0%     | 0%     | 0%             |
| Vasco         |            53 |                 0 |             53 | 53–53          | 0%       | 0%     | 0%     | 0%             |
| Atletico-MG   |            52 |                 0 |             52 | 52–52          | 0%       | 0%     | 0%     | 0%             |
| Sao Paulo     |            49 |                 0 |             49 | 49–49          | 0%       | 0%     | 0%     | 0%             |
| Corinthians   |            47 |                 0 |             47 | 47–47          | 0%       | 0%     | 0%     | 0%             |
| Coritiba      |            47 |                 0 |             47 | 47–47          | 0%       | 0%     | 0%     | 0%             |
| Vitoria       |            44 |                 0 |             44 | 44–44          | 0%       | 0%     | 0%     | 0%             |
| Gremio        |            44 |                 0 |             44 | 44–44          | 0%       | 0%     | 0%     | 0%             |
| Mirassol      |            44 |                 0 |             44 | 44–44          | 0%       | 0%     | 0%     | 0%             |
| Botafogo-RJ   |            43 |                 0 |             43 | 43–43          | 0%       | 0%     | 0%     | 100,0%         |
| Internacional |            41 |                 0 |             41 | 41–41          | 0%       | 0%     | 0%     | 100,0%         |
| Remo          |            32 |                 0 |             32 | 32–32          | 0%       | 0%     | 0%     | 100,0%         |
| Chapecoense   |            25 |                 0 |             25 | 25–25          | 0%       | 0%     | 0%     | 100,0%         |

`faixa_pontos` vai do percentil 5 ao 95. `top4`/`top6` medem posição na tabela, não vaga garantida: a distribuição de vagas da Libertadores muda quando campeões da Copa do Brasil ou da própria Libertadores terminam no G6.

![Posições](img/simulacao_2026.png)

## Limites

O modelo só sabe placares: não vê elenco, lesões, suspensões, troca de técnico nem a disputa simultânea de outras competições (que pesa na reta final). As probabilidades de 2016–2025 ficaram calibradas, mas atrás das odds de fechamento (ver `relatorios/elo.md`).
