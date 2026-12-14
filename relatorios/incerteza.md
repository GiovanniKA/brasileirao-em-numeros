# Incerteza

Gerado por `scripts/incerteza.py`.

## 1. Quanto a força de cada clube é incerta (Elo v2)

30 conjuntos de parâmetros sorteados da faixa bayesiana (K de 7 a 16, regressão de 4% a 37%, pesos de copa e estaduais).
Elo na mesma referência (média da Série A 2026 = 1500), com faixa de 90%:

| clube         |   pontos |   Elo central |   faixa (de) |   faixa (até) |   largura |
|:--------------|---------:|--------------:|-------------:|--------------:|----------:|
| Flamengo      |       82 |          1668 |         1643 |          1690 |        47 |
| Palmeiras     |       75 |          1636 |         1620 |          1649 |        30 |
| Cruzeiro      |       72 |          1589 |         1568 |          1604 |        36 |
| Fluminense    |       63 |          1555 |         1544 |          1561 |        16 |
| Bahia         |       60 |          1518 |         1512 |          1521 |         9 |
| Athletico-PR  |       58 |          1487 |         1485 |          1491 |         7 |
| Santos        |       56 |          1510 |         1500 |          1520 |        20 |
| Bragantino    |       53 |          1486 |         1478 |          1494 |        15 |
| Vasco         |       53 |          1520 |         1498 |          1541 |        43 |
| Atletico-MG   |       52 |          1493 |         1488 |          1502 |        13 |
| Sao Paulo     |       49 |          1491 |         1484 |          1499 |        16 |
| Corinthians   |       47 |          1510 |         1503 |          1519 |        16 |
| Coritiba      |       47 |          1435 |         1420 |          1447 |        26 |
| Vitoria       |       44 |          1448 |         1440 |          1456 |        16 |
| Gremio        |       44 |          1494 |         1488 |          1502 |        14 |
| Mirassol      |       44 |          1477 |         1471 |          1481 |        10 |
| Botafogo-RJ   |       43 |          1470 |         1452 |          1493 |        41 |
| Internacional |       41 |          1473 |         1458 |          1488 |        30 |
| Remo          |       32 |          1385 |         1368 |          1400 |        32 |
| Chapecoense   |       25 |          1357 |         1342 |          1376 |        34 |

A faixa típica é de ±9 pontos de Elo. A ordem dos clubes quase não muda; o que muda é a distância entre eles.

## 2. A simulação com essa incerteza

Probabilidade central e, entre parênteses, a faixa de 90% entre os 30 conjuntos (só quando passa de 2 pontos percentuais):

| clube         | titulo   | top4   | top6   | rebaixamento   |
|:--------------|:---------|:-------|:-------|:---------------|
| Flamengo      | 100%     | 100%   | 100%   | 0%             |
| Palmeiras     | 0%       | 100%   | 100%   | 0%             |
| Cruzeiro      | 0%       | 100%   | 100%   | 0%             |
| Fluminense    | 0%       | 100%   | 100%   | 0%             |
| Bahia         | 0%       | 0%     | 100%   | 0%             |
| Athletico-PR  | 0%       | 0%     | 100%   | 0%             |
| Santos        | 0%       | 0%     | 0%     | 0%             |
| Bragantino    | 0%       | 0%     | 0%     | 0%             |
| Vasco         | 0%       | 0%     | 0%     | 0%             |
| Atletico-MG   | 0%       | 0%     | 0%     | 0%             |
| Sao Paulo     | 0%       | 0%     | 0%     | 0%             |
| Corinthians   | 0%       | 0%     | 0%     | 0%             |
| Coritiba      | 0%       | 0%     | 0%     | 0%             |
| Vitoria       | 0%       | 0%     | 0%     | 0%             |
| Gremio        | 0%       | 0%     | 0%     | 0%             |
| Mirassol      | 0%       | 0%     | 0%     | 0%             |
| Botafogo-RJ   | 0%       | 0%     | 0%     | 100%           |
| Internacional | 0%       | 0%     | 0%     | 100%           |
| Remo          | 0%       | 0%     | 0%     | 100%           |
| Chapecoense   | 0%       | 0%     | 0%     | 100%           |

## 3. A tabela tem empates técnicos

Com o acaso de cerca de ±10 pontos percentuais na diferença de aproveitamento entre dois clubes nesta altura do campeonato,
a campanha de cada clube é compatível com esta faixa de posições (a força real pode estar em qualquer ponto dela):

|   posicao | clube         |   pontos | posição compatível com a campanha   |
|----------:|:--------------|---------:|:------------------------------------|
|         1 | Flamengo      |       82 | 1º a 3º                             |
|         2 | Palmeiras     |       75 | 1º a 3º                             |
|         3 | Cruzeiro      |       72 | 1º a 4º                             |
|         4 | Fluminense    |       63 | 3º a 10º                            |
|         5 | Bahia         |       60 | 4º a 11º                            |
|         6 | Athletico-PR  |       58 | 4º a 13º                            |
|         7 | Santos        |       56 | 4º a 13º                            |
|         8 | Bragantino    |       53 | 4º a 17º                            |
|         9 | Vasco         |       53 | 4º a 17º                            |
|        10 | Atletico-MG   |       52 | 4º a 18º                            |
|        11 | Sao Paulo     |       49 | 5º a 18º                            |
|        12 | Corinthians   |       47 | 6º a 18º                            |
|        13 | Coritiba      |       47 | 6º a 18º                            |
|        14 | Vitoria       |       44 | 8º a 18º                            |
|        15 | Gremio        |       44 | 8º a 18º                            |
|        15 | Mirassol      |       44 | 8º a 18º                            |
|        17 | Botafogo-RJ   |       43 | 8º a 19º                            |
|        18 | Internacional |       41 | 10º a 19º                           |
|        19 | Remo          |       32 | 17º a 20º                           |
|        20 | Chapecoense   |       25 | 19º a 20º                           |

## Recomendação de como mostrar

- **Probabilidades da simulação:** número central, e a faixa só quando ela muda a leitura (largura de 5 pontos ou mais).
  A sorte dos jogos já está no número; a faixa mostra o que vem da incerteza do modelo.
- **Elo:** faixa sempre que comparar dois clubes próximos; em rankings, agrupar quem está dentro da mesma faixa.
- **Tabela e rankings de jogadores:** marcar "empate técnico" quando a diferença está dentro do acaso, como no impacto em campo.
