# Incerteza

Gerado por `scripts/incerteza.py`.

## 1. Quanto a força de cada clube é incerta (Elo v2)

30 conjuntos de parâmetros sorteados da faixa bayesiana (K de 7 a 16, regressão de 4% a 37%, pesos de copa e estaduais).
Elo na mesma referência (média da Série A 2026 = 1500), com faixa de 90%:

| clube         |   pontos |   Elo central |   faixa (de) |   faixa (até) |   largura |
|:--------------|---------:|--------------:|-------------:|--------------:|----------:|
| Flamengo      |       80 |          1675 |         1647 |          1700 |        53 |
| Palmeiras     |       74 |          1650 |         1629 |          1665 |        36 |
| Cruzeiro      |       66 |          1580 |         1562 |          1592 |        31 |
| Fluminense    |       63 |          1566 |         1554 |          1575 |        22 |
| Athletico-PR  |       57 |          1496 |         1493 |          1501 |         7 |
| Bahia         |       54 |          1507 |         1501 |          1511 |        10 |
| Atletico-MG   |       51 |          1509 |         1506 |          1515 |         9 |
| Bragantino    |       50 |          1485 |         1477 |          1493 |        16 |
| Santos        |       50 |          1508 |         1498 |          1518 |        20 |
| Vasco         |       47 |          1504 |         1486 |          1523 |        37 |
| Coritiba      |       45 |          1429 |         1414 |          1441 |        27 |
| Sao Paulo     |       44 |          1483 |         1475 |          1495 |        20 |
| Botafogo-RJ   |       42 |          1485 |         1471 |          1504 |        33 |
| Vitoria       |       41 |          1447 |         1438 |          1455 |        17 |
| Mirassol      |       41 |          1473 |         1467 |          1476 |         9 |
| Corinthians   |       40 |          1493 |         1480 |          1507 |        27 |
| Internacional |       38 |          1484 |         1472 |          1497 |        25 |
| Gremio        |       38 |          1491 |         1481 |          1502 |        22 |
| Remo          |       32 |          1398 |         1379 |          1415 |        36 |
| Chapecoense   |       21 |          1337 |         1314 |          1363 |        49 |

A faixa típica é de ±12 pontos de Elo. A ordem dos clubes quase não muda; o que muda é a distância entre eles.

## 2. A simulação com essa incerteza

Probabilidade central e, entre parênteses, a faixa de 90% entre os 30 conjuntos (só quando passa de 2 pontos percentuais):

| clube         | titulo   | top4   | top6          | rebaixamento   |
|:--------------|:---------|:-------|:--------------|:---------------|
| Flamengo      | 100%     | 100%   | 100%          | 0%             |
| Palmeiras     | 0%       | 100%   | 100%          | 0%             |
| Cruzeiro      | 0%       | 100%   | 100%          | 0%             |
| Fluminense    | 0%       | 99%    | 100%          | 0%             |
| Athletico-PR  | 0%       | 1%     | 98%           | 0%             |
| Bahia         | 0%       | 0%     | 48% (46%–50%) | 0%             |
| Atletico-MG   | 0%       | 0%     | 37% (35%–39%) | 0%             |
| Bragantino    | 0%       | 0%     | 1%            | 0%             |
| Santos        | 0%       | 0%     | 16% (14%–17%) | 0%             |
| Vasco         | 0%       | 0%     | 0%            | 0%             |
| Coritiba      | 0%       | 0%     | 0%            | 0%             |
| Sao Paulo     | 0%       | 0%     | 0%            | 0%             |
| Botafogo-RJ   | 0%       | 0%     | 0%            | 3%             |
| Vitoria       | 0%       | 0%     | 0%            | 17% (16%–18%)  |
| Mirassol      | 0%       | 0%     | 0%            | 37% (35%–41%)  |
| Corinthians   | 0%       | 0%     | 0%            | 22% (20%–24%)  |
| Internacional | 0%       | 0%     | 0%            | 55% (52%–57%)  |
| Gremio        | 0%       | 0%     | 0%            | 66% (64%–68%)  |
| Remo          | 0%       | 0%     | 0%            | 100%           |
| Chapecoense   | 0%       | 0%     | 0%            | 100%           |

## 3. A tabela tem empates técnicos

Com o acaso de cerca de ±10 pontos percentuais na diferença de aproveitamento entre dois clubes nesta altura do campeonato,
a campanha de cada clube é compatível com esta faixa de posições (a força real pode estar em qualquer ponto dela):

|   posicao | clube         |   pontos | posição compatível com a campanha   |
|----------:|:--------------|---------:|:------------------------------------|
|         1 | Flamengo      |       80 | 1º a 2º                             |
|         2 | Palmeiras     |       74 | 1º a 3º                             |
|         3 | Cruzeiro      |       66 | 2º a 5º                             |
|         4 | Fluminense    |       63 | 3º a 7º                             |
|         5 | Athletico-PR  |       57 | 3º a 10º                            |
|         6 | Bahia         |       54 | 4º a 13º                            |
|         7 | Atletico-MG   |       51 | 4º a 14º                            |
|         8 | Bragantino    |       50 | 5º a 16º                            |
|         9 | Santos        |       50 | 5º a 16º                            |
|        10 | Vasco         |       47 | 5º a 18º                            |
|        11 | Coritiba      |       45 | 6º a 18º                            |
|        12 | Sao Paulo     |       44 | 6º a 18º                            |
|        13 | Botafogo-RJ   |       42 | 6º a 18º                            |
|        14 | Vitoria       |       41 | 7º a 19º                            |
|        15 | Mirassol      |       41 | 8º a 19º                            |
|        16 | Corinthians   |       40 | 8º a 19º                            |
|        17 | Internacional |       38 | 10º a 19º                           |
|        18 | Gremio        |       38 | 10º a 19º                           |
|        19 | Remo          |       32 | 14º a 19º                           |
|        20 | Chapecoense   |       21 | 20º a 20º                           |

## Recomendação de como mostrar

- **Probabilidades da simulação:** número central, e a faixa só quando ela muda a leitura (largura de 5 pontos ou mais).
  A sorte dos jogos já está no número; a faixa mostra o que vem da incerteza do modelo.
- **Elo:** faixa sempre que comparar dois clubes próximos; em rankings, agrupar quem está dentro da mesma faixa.
- **Tabela e rankings de jogadores:** marcar "empate técnico" quando a diferença está dentro do acaso, como no impacto em campo.
