# Incerteza

Gerado por `scripts/incerteza.py`.

## 1. Quanto a força de cada clube é incerta (Elo v2)

30 conjuntos de parâmetros sorteados da faixa bayesiana (K de 7 a 16, regressão de 4% a 37%, pesos de copa e estaduais).
Elo na mesma referência (média da Série A 2026 = 1500), com faixa de 90%:

| clube         |   pontos |   Elo central |   faixa (de) |   faixa (até) |   largura |
|:--------------|---------:|--------------:|-------------:|--------------:|----------:|
| Flamengo      |       79 |          1673 |         1646 |          1699 |        53 |
| Palmeiras     |       73 |          1651 |         1630 |          1666 |        37 |
| Cruzeiro      |       63 |          1577 |         1559 |          1589 |        30 |
| Fluminense    |       60 |          1564 |         1552 |          1572 |        20 |
| Athletico-PR  |       54 |          1492 |         1490 |          1496 |         6 |
| Bahia         |       54 |          1516 |         1510 |          1519 |         8 |
| Atletico-MG   |       51 |          1509 |         1506 |          1515 |         9 |
| Santos        |       50 |          1508 |         1498 |          1518 |        20 |
| Bragantino    |       47 |          1481 |         1473 |          1489 |        16 |
| Vasco         |       47 |          1508 |         1489 |          1529 |        40 |
| Sao Paulo     |       44 |          1483 |         1475 |          1495 |        20 |
| Botafogo-RJ   |       42 |          1485 |         1471 |          1504 |        33 |
| Coritiba      |       42 |          1421 |         1407 |          1433 |        27 |
| Vitoria       |       41 |          1447 |         1438 |          1455 |        17 |
| Mirassol      |       41 |          1476 |         1470 |          1479 |        10 |
| Corinthians   |       40 |          1493 |         1480 |          1507 |        27 |
| Internacional |       38 |          1484 |         1472 |          1497 |        25 |
| Gremio        |       38 |          1491 |         1481 |          1502 |        22 |
| Remo          |       32 |          1402 |         1381 |          1420 |        39 |
| Chapecoense   |       21 |          1341 |         1318 |          1366 |        47 |

A faixa típica é de ±12 pontos de Elo. A ordem dos clubes quase não muda; o que muda é a distância entre eles.

## 2. A simulação com essa incerteza

Probabilidade central e, entre parênteses, a faixa de 90% entre os 30 conjuntos (só quando passa de 2 pontos percentuais):

| clube         | titulo   | top4   | top6          | rebaixamento   |
|:--------------|:---------|:-------|:--------------|:---------------|
| Flamengo      | 99%      | 100%   | 100%          | 0%             |
| Palmeiras     | 1%       | 100%   | 100%          | 0%             |
| Cruzeiro      | 0%       | 100%   | 100%          | 0%             |
| Fluminense    | 0%       | 96%    | 100%          | 0%             |
| Athletico-PR  | 0%       | 2%     | 85% (85%–87%) | 0%             |
| Bahia         | 0%       | 1%     | 76% (74%–77%) | 0%             |
| Atletico-MG   | 0%       | 0%     | 26% (24%–28%) | 0%             |
| Santos        | 0%       | 0%     | 12% (10%–13%) | 0%             |
| Bragantino    | 0%       | 0%     | 1%            | 0%             |
| Vasco         | 0%       | 0%     | 1%            | 0%             |
| Sao Paulo     | 0%       | 0%     | 0%            | 0%             |
| Botafogo-RJ   | 0%       | 0%     | 0%            | 3%             |
| Coritiba      | 0%       | 0%     | 0%            | 12% (11%–15%)  |
| Vitoria       | 0%       | 0%     | 0%            | 16% (16%–18%)  |
| Mirassol      | 0%       | 0%     | 0%            | 26% (23%–26%)  |
| Corinthians   | 0%       | 0%     | 0%            | 21% (20%–23%)  |
| Internacional | 0%       | 0%     | 0%            | 58% (52%–58%)  |
| Gremio        | 0%       | 0%     | 0%            | 65% (65%–68%)  |
| Remo          | 0%       | 0%     | 0%            | 100%           |
| Chapecoense   | 0%       | 0%     | 0%            | 100%           |

## 3. A tabela tem empates técnicos

Com o acaso de cerca de ±10 pontos percentuais na diferença de aproveitamento entre dois clubes nesta altura do campeonato,
a campanha de cada clube é compatível com esta faixa de posições (a força real pode estar em qualquer ponto dela):

|   posicao | clube         |   pontos | posição compatível com a campanha   |
|----------:|:--------------|---------:|:------------------------------------|
|         1 | Flamengo      |       79 | 1º a 2º                             |
|         2 | Palmeiras     |       73 | 1º a 3º                             |
|         3 | Cruzeiro      |       63 | 2º a 6º                             |
|         4 | Fluminense    |       60 | 3º a 8º                             |
|         5 | Athletico-PR  |       54 | 3º a 11º                            |
|         6 | Bahia         |       54 | 3º a 11º                            |
|         7 | Atletico-MG   |       51 | 4º a 15º                            |
|         8 | Santos        |       50 | 4º a 16º                            |
|         9 | Bragantino    |       47 | 5º a 18º                            |
|        10 | Vasco         |       47 | 5º a 18º                            |
|        11 | Sao Paulo     |       44 | 5º a 18º                            |
|        12 | Botafogo-RJ   |       42 | 7º a 19º                            |
|        13 | Coritiba      |       42 | 7º a 19º                            |
|        14 | Vitoria       |       41 | 7º a 19º                            |
|        15 | Mirassol      |       41 | 7º a 19º                            |
|        16 | Corinthians   |       40 | 8º a 19º                            |
|        17 | Internacional |       38 | 9º a 19º                            |
|        18 | Gremio        |       38 | 9º a 19º                            |
|        19 | Remo          |       32 | 12º a 19º                           |
|        20 | Chapecoense   |       21 | 20º a 20º                           |

## Recomendação de como mostrar

- **Probabilidades da simulação:** número central, e a faixa só quando ela muda a leitura (largura de 5 pontos ou mais).
  A sorte dos jogos já está no número; a faixa mostra o que vem da incerteza do modelo.
- **Elo:** faixa sempre que comparar dois clubes próximos; em rankings, agrupar quem está dentro da mesma faixa.
- **Tabela e rankings de jogadores:** marcar "empate técnico" quando a diferença está dentro do acaso, como no impacto em campo.
