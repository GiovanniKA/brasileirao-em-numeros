# Histórias dos jogadores da Série A

Gerado por `scripts/historias.py` (eventos lance a lance e escalações da ESPN, transferências do Transfermarkt). Foco no Palmeiras, depois Flamengo e Corinthians. Gráficos nas cores dos clubes.

## 0. Índice completo por posição (2016–2026)

Cada jogador, em cada temporada (900+ minutos), recebe um índice de 0 a 100: a média ponderada dos seus percentis contra os
do mesmo papel naquele ano. O papel vem do código de posição da ESPN em cada jogo (o mais frequente): zagueiro, lateral,
volante, meia, atacante ou goleiro. Os pesos de cada papel estão em `PESOS` no script. Medidas novas: impacto (pontos por
jogo do time com ele em campo 45+ min, menos sem ele, puxado para zero com poucos jogos), defesa relativa (gols sofridos
por 90 com e sem ele) e uso (fração dos minutos do time). Desde 2014, desarmes do Cartola FC. Nas temporadas que o FotMob cobre inteiras
(hoje: 2024, 2025, 2026), metade do peso vai para passes, duelos, desarmes, xG e nota do FotMob
(`PESOSFM` em externos.py) e metade para as medidas acima.

**Atacantes** (4+ temporadas com 900+ minutos):

| nome            | clubes                  |   temporadas |   indice_medio |   melhor_temporada |
|:----------------|:------------------------|-------------:|---------------:|-------------------:|
| Neymar          | Santos                  |            6 |             78 |               2012 |
| Pedro           | Flamengo, Fluminense    |            8 |             76 |               2022 |
| Vitor Roque     | Athletico-PR, Palmeiras |            4 |             76 |               2023 |
| Hulk            | Atletico-MG, Fluminense |            6 |             70 |               2021 |
| Fred            | Fluminense, Atletico-MG |           11 |             70 |               2012 |
| Paolo Guerrero  | Corinthians, Flamengo   |            7 |             68 |               2014 |
| Vitinho         | Flamengo, Internacional |            7 |             68 |               2019 |
| Gabriel Barbosa | Santos, Flamengo        |           11 |             67 |               2019 |

**Meias** (4+ temporadas com 900+ minutos):

| nome                   | clubes                   |   temporadas |   indice_medio |   melhor_temporada |
|:-----------------------|:-------------------------|-------------:|---------------:|-------------------:|
| Giorgian de Arrascaeta | Flamengo, Cruzeiro       |           12 |             84 |               2018 |
| Raphael Veiga          | Palmeiras, Coritiba      |            8 |             77 |               2023 |
| Nenê                   | Vasco, Fluminense        |            7 |             75 |               2015 |
| Jhon Arias             | Fluminense, Palmeiras    |            6 |             74 |               2022 |
| Jefferson Savarino     | Atletico-MG, Botafogo-RJ |            5 |             73 |               2020 |
| Ferreira               | Gremio, Sao Paulo        |            4 |             71 |               2024 |
| Gustavo Scarpa         | Palmeiras, Fluminense    |            9 |             71 |               2022 |
| Luiz Henrique          | Fluminense, Botafogo-RJ  |            4 |             70 |               2021 |

**Volantes** (4+ temporadas com 900+ minutos):

| nome                | clubes                       |   temporadas |   indice_medio |   melhor_temporada |
|:--------------------|:-----------------------------|-------------:|---------------:|-------------------:|
| Paulo Baier         | Athletico-PR                 |            4 |             65 |               2013 |
| Renato Augusto      | Corinthians                  |            6 |             61 |               2023 |
| Andrés D'Alessandro | Internacional                |           10 |             61 |               2014 |
| Bernard             | Atletico-MG                  |            5 |             60 |               2012 |
| Jean                | Sao Paulo, Fluminense        |            6 |             59 |               2012 |
| Rodrigo Nestor      | Sao Paulo, Bahia             |            5 |             59 |               2022 |
| Ralf                | Corinthians, Gremio Prudente |            9 |             59 |               2019 |
| Wagner              | Fluminense, Vasco            |            6 |             58 |               2014 |

**Laterais** (4+ temporadas com 900+ minutos):

| nome             | clubes                  |   temporadas |   indice_medio |   melhor_temporada |
|:-----------------|:------------------------|-------------:|---------------:|-------------------:|
| William          | Cruzeiro, Internacional |            6 |             69 |               2016 |
| Joaquín Piquerez | Palmeiras               |            6 |             66 |               2023 |
| René             | Sport, Flamengo         |           11 |             64 |               2022 |
| Matheus Bidu     | Corinthians             |            4 |             63 |               2024 |
| Egídio           | Cruzeiro, Palmeiras     |            9 |             62 |               2014 |
| Ayrton Lucas     | Flamengo, Fluminense    |            6 |             62 |               2022 |
| Marcos Rocha     | Palmeiras, Atletico-MG  |           12 |             60 |               2022 |
| Marlon Lopes     | America-MG, Remo        |            4 |             59 |               2021 |

**Zagueiros** (4+ temporadas com 900+ minutos):

| nome           | clubes                     |   temporadas |   indice_medio |   melhor_temporada |
|:---------------|:---------------------------|-------------:|---------------:|-------------------:|
| Sabino         | Sao Paulo, Coritiba        |            5 |             71 |               2020 |
| Víctor Cuesta  | Internacional, Botafogo-RJ |            6 |             70 |               2023 |
| Fabrício Bruno | Cruzeiro, Flamengo         |            9 |             65 |               2023 |
| Pedro Geromel  | Gremio                     |            8 |             65 |               2017 |
| David Braz     | Santos, Flamengo           |           10 |             65 |               2014 |
| Murilo         | Palmeiras, Cruzeiro        |            6 |             65 |               2022 |
| João Victor    | Vasco, Atletico-GO         |            4 |             63 |               2021 |
| Gustavo Gómez  | Palmeiras                  |            9 |             63 |               2018 |

**Goleiros** (4+ temporadas com 900+ minutos):

| nome             | clubes                  |   temporadas |   indice_medio |   melhor_temporada |
|:-----------------|:------------------------|-------------:|---------------:|-------------------:|
| Weverton         | Palmeiras, Athletico-PR |           13 |             75 |               2023 |
| Santos           | Athletico-PR, Flamengo  |            6 |             75 |               2019 |
| Marcelo Grohe    | Gremio                  |            5 |             74 |               2014 |
| Agustín Rossi    | Flamengo                |            4 |             68 |               2025 |
| Danilo Fernandes | Internacional, Sport    |            4 |             68 |               2016 |
| Rafael           | Santos, Cruzeiro        |            4 |             67 |               2023 |
| Walter           | Cuiaba, Corinthians     |            8 |             67 |               2025 |
| Marcelo Lomba    | Bahia, Flamengo         |            4 |             65 |               2013 |

**Palmeiras, o melhor de cada posição por temporada (pelo índice):**

|   temporada | Goleiro        | Zagueiro       | Lateral          | Volante           | Meia             | Atacante                   |
|------------:|:---------------|:---------------|:-----------------|:------------------|:-----------------|:---------------------------|
|        2008 | Marco Silveira | Leandro        | nan              | Diego Souza       | nan              | Alexander Pereira          |
|        2009 | Marco Silveira | Mauricio Ramos | nan              | Diego Souza       | nan              | José Ortigoza              |
|        2010 | Deola          | Vitor          | nan              | Márcio Araújo     | Marcos Assunçao  | Henrique de Souza Ewerthon |
|        2011 | Marco Silveira | Tinga          | nan              | Márcio Araújo     | Marcos Assunçao  | Luan                       |
|        2012 | Bruno          | Henrique       | nan              | Márcio Araújo     | Marcos Assunçao  | Herná Barcos               |
|        2014 | Fernando Prass | Lúcio          | Victor Luis      | nan               | Jorge Valdívia   | Henrique Dourado           |
|        2015 | Fernando Prass | Victor Ramos   | Egídio           | nan               | Dudu             | Alecsandro                 |
|        2016 | Jaílson        | Yerry Mina     | Zé Roberto       | nan               | Cleiton Xavier   | Gabriel Jesus              |
|        2017 | Fernando Prass | Juninho        | Mayke            | Thiago Santos     | Alejandro Guerra | Deyverson                  |
|        2018 | Weverton       | Luan           | Mayke            | nan               | Dudu             | Deyverson                  |
|        2019 | Weverton       | Gustavo Gómez  | Marcos Rocha     | nan               | Dudu             | Luiz Adriano               |
|        2020 | Weverton       | Gustavo Gómez  | Matías Viña      | Danilo Santos     | Raphael Veiga    | Luiz Adriano               |
|        2021 | Jaílson        | Felipe Melo    | Joaquín Piquerez | Patrick de Paula  | Raphael Veiga    | Deyverson                  |
|        2022 | Weverton       | Murilo         | Marcos Rocha     | nan               | Gustavo Scarpa   | Rony                       |
|        2023 | Weverton       | Murilo         | Joaquín Piquerez | nan               | Raphael Veiga    | Endrick                    |
|        2024 | Weverton       | Murilo         | Marcos Rocha     | nan               | Estêvão          | José Manuel López          |
|        2025 | Weverton       | Gustavo Gómez  | Joaquín Piquerez | Emiliano Martínez | Maurício         | Vitor Roque                |
|        2026 | Carlos Miguel  | Gustavo Gómez  | Joaquín Piquerez | Lucas Evangelista | Jhon Arias       | José Manuel López          |

**Bom senso: números altos com alerta** (o índice alto pode enganar):

| nome                   | clube       |   temporada | funcao   |   indice | alertas                                      |
|:-----------------------|:------------|------------:|:---------|---------:|:---------------------------------------------|
| Neymar                 | Santos      |        2012 | Atacante |       97 | o time joga para ele                         |
| Nenê                   | Vasco       |        2015 | Meia     |       97 | muitos gols de pênalti, o time joga para ele |
| Róger Guedes           | Atletico-MG |        2018 | Meia     |       95 | o time joga para ele, amostra pequena        |
| Giorgian de Arrascaeta | Cruzeiro    |        2018 | Meia     |       92 | o time joga para ele, amostra pequena        |
| Marinho                | Santos      |        2020 | Atacante |       92 | muitos gols de pênalti, o time joga para ele |
| Giorgian de Arrascaeta | Flamengo    |        2025 | Meia     |       89 | o time joga para ele                         |
| Ademir                 | America-MG  |        2021 | Meia     |       89 | muitos gols de pênalti, o time joga para ele |
| Marinho                | Vitoria     |        2016 | Meia     |       89 | o time joga para ele                         |

## 1. Os gols que valem pontos

Cada gol vale o que mudou no resultado: o gol de um 1 a 0 vale 2 pontos (sem ele, empate), o gol de empate num 1 a 1 vale 1,
o quarto gol de um 4 a 0 vale zero. Somando, 2008–2026 (gols contra ficam de fora):

![Pontos gerados](img/pontos_gerados.png)

| nome                   | clube       | periodo   |   gols |   pontos |   pontos_por_gol |
|:-----------------------|:------------|:----------|-------:|---------:|-----------------:|
| Fred                   | Fluminense  | 2009–2022 |    131 |      113 |             0.86 |
| Gabriel Barbosa        | Flamengo    | 2014–2026 |    134 |       78 |             0.58 |
| Luciano                | Sao Paulo   | 2014–2026 |     93 |       75 |             0.81 |
| Wellington Paulista    | Cruzeiro    | 2008–2023 |    100 |       75 |             0.75 |
| Diego Souza            | Sport       | 2010–2021 |     99 |       74 |             0.75 |
| Eduardo Sasha          | Bragantino  | 2014–2026 |     70 |       65 |             0.93 |
| Pedro                  | Flamengo    | 2017–2026 |    105 |       61 |             0.58 |
| Hulk                   | Atletico-MG | 2021–2026 |     71 |       58 |             0.82 |
| Germán Cano            | Fluminense  | 2020–2026 |     61 |       56 |             0.92 |
| Giorgian de Arrascaeta | Flamengo    | 2015–2026 |     81 |       56 |             0.69 |
| Yago Pikachu           | Fortaleza   | 2017–2026 |     46 |       51 |             1.11 |
| Gilberto               | Bahia       | 2011–2025 |     81 |       51 |             0.63 |
| Rafael Moura           | Goias       | 2014–2020 |     45 |       49 |             1.09 |
| Paolo Guerrero         | Corinthians | 2012–2021 |     56 |       49 |             0.88 |
| Willian                | Palmeiras   | 2011–2023 |     69 |       48 |             0.7  |

**Gols mais "valiosos" por gol** (mín. 40 gols): Yago Pikachu (1.11), Rafael Moura (1.09), Nenê (1.05), Pedro Raúl (1.00), Eduardo Sasha (0.93).
**Muitos gols, poucos pontos** (gols em jogos já decididos): Keno (0.43), Washington (0.46), Rony (0.49), André Lima (0.53).

### Palmeiras: quem mais gerou pontos

| nome              |   gols |   pontos |
|:------------------|-------:|---------:|
| José Manuel López |     39 |       35 |
| Raphael Veiga     |     49 |       34 |
| Dudu              |     53 |       27 |
| Willian           |     32 |       24 |
| Deyverson         |     25 |       19 |
| Diego Souza       |     14 |       17 |
| Gustavo Scarpa    |     18 |       17 |
| Gustavo Gómez     |     25 |       15 |

### Flamengo: quem mais gerou pontos

| nome                   |   gols |   pontos |
|:-----------------------|-------:|---------:|
| Pedro                  |     88 |       48 |
| Gabriel Barbosa        |     71 |       45 |
| Giorgian de Arrascaeta |     59 |       37 |
| Bruno Henrique         |     60 |       30 |
| Hernane                |     18 |       20 |
| Carlos Renato de Abreu |     16 |       20 |
| Éverton                |     15 |       18 |
| Ronaldinho             |     15 |       16 |

### Corinthians: quem mais gerou pontos

| nome           |   gols |   pontos |
|:---------------|-------:|---------:|
| Fábio Santos   |     19 |       30 |
| Yuri Alberto   |     46 |       29 |
| Jô             |     32 |       26 |
| Jadson         |     27 |       23 |
| Róger Guedes   |     24 |       21 |
| Paulinho       |     21 |       20 |
| Paolo Guerrero |     23 |       20 |
| Ángel Romero   |     30 |       19 |

## 2. Decisivos no fim do jogo (gols do 80' em diante que mudaram o resultado)

**Clubes** (8+ temporadas, pontos por temporada vindos desses gols):

| clube       |   gols_decisivos |   pontos |   por_temporada |
|:------------|-----------------:|---------:|----------------:|
| Flamengo    |               99 |      161 |            8.47 |
| Atletico-MG |               99 |      160 |            8.42 |
| Bahia       |               67 |      106 |            8.15 |
| Fluminense  |               89 |      147 |            7.74 |
| Ceara       |               40 |       58 |            7.25 |
| Corinthians |               84 |      130 |            7.22 |
| Chapecoense |               38 |       56 |            7    |
| Palmeiras   |               76 |      125 |            6.94 |

Palmeiras: 6.94 pontos por temporada vindos desses gols, 8º entre os 21 clubes.

**Jogadores:**

| nome            | clube       |   gols |   pontos |
|:----------------|:------------|-------:|---------:|
| Gabriel Barbosa | Flamengo    |     13 |       20 |
| Pedro           | Flamengo    |     11 |       18 |
| Willian         | Palmeiras   |      8 |       16 |
| Luciano         | Sao Paulo   |      9 |       16 |
| Pedro Raúl      | Goias       |     11 |       16 |
| Fred            | Fluminense  |     10 |       16 |
| Bruno Henrique  | Flamengo    |      9 |       15 |
| Róger Guedes    | Corinthians |      8 |       15 |
| Alan Kardec     | Sao Paulo   |      8 |       14 |
| André           | Sport       |      9 |       12 |

## 3. Duplas garçom → artilheiro (2014–2026)

| garçom                 | artilheiro       | clube       |   gols |   pontos |
|:-----------------------|:-----------------|:------------|-------:|---------:|
| Giorgian de Arrascaeta | Pedro            | Flamengo    |     14 |        9 |
| Giorgian de Arrascaeta | Bruno Henrique   | Flamengo    |     13 |        4 |
| Giorgian de Arrascaeta | Gabriel Barbosa  | Flamengo    |     12 |        2 |
| Hulk                   | Paulinho         | Atletico-MG |     10 |        7 |
| Matheus Pereira        | Kaio Jorge       | Cruzeiro    |      9 |        3 |
| Jhon Arias             | Germán Cano      | Fluminense  |      9 |       12 |
| Gustavo Scarpa         | Rony             | Palmeiras   |      8 |        1 |
| Ytalo                  | Claudinho        | Bragantino  |      7 |        3 |
| Bruno Henrique         | Pedro            | Flamengo    |      7 |        5 |
| Samuel Lino            | Pedro            | Flamengo    |      7 |        4 |
| Cazares                | Fred             | Atletico-MG |      6 |        3 |
| Lucas Lima             | Ricardo Oliveira | Santos      |      6 |        3 |

**Palmeiras:**

| garçom         | artilheiro    |   gols |   pontos |
|:---------------|:--------------|-------:|---------:|
| Gustavo Scarpa | Rony          |      8 |        1 |
| Dudu           | Deyverson     |      5 |        2 |
| Gustavo Scarpa | Raphael Veiga |      5 |        2 |
| Dudu           | Gustavo Gómez |      4 |        2 |
| Raphael Veiga  | Rony          |      4 |        0 |
| Willian        | Deyverson     |      3 |        4 |

## 4. Onde nascem os gols (2010–2026, sem pênaltis)

Na liga, 15% dos gols saem de fora da área e 22% são de cabeça. Distância média do gol: 10.1 m.

![Mapa](img/mapa_gols_palmeiras.png)

**Clubes que mais marcam de fora da área:** Bragantino (19%), Botafogo-RJ (18%), Vitoria (16%), Palmeiras (16%), Gremio (16%).
**Clubes que mais marcam de cabeça:** Vasco (25%), Fluminense (25%), Athletico-PR (24%), Coritiba (23%), Botafogo-RJ (23%).
**Palmeiras, Flamengo e Corinthians:** Corinthians: 14% de fora, 21% de cabeça; Flamengo: 14% de fora, 22% de cabeça; Palmeiras: 16% de fora, 23% de cabeça.

**Mais gols de fora da área:**

| nome                   | clube       |   gols |   de fora da área |
|:-----------------------|:------------|-------:|------------------:|
| Hulk                   | Atletico-MG |     52 |                20 |
| Marinho                | Santos      |     46 |                18 |
| Marcos Assunçao        | Palmeiras   |     15 |                13 |
| Giorgian de Arrascaeta | Flamengo    |     76 |                12 |
| Gustavo Scarpa         | Fluminense  |     29 |                12 |
| Raphael Veiga          | Palmeiras   |     45 |                12 |
| Lucas Moura            | Sao Paulo   |     29 |                11 |
| Gilberto               | Bahia       |     66 |                11 |

## 5. Custo-benefício (contratações entre clubes da Série A com valor no Transfermarkt)

Pontos gerados pelos gols do jogador no clube novo, por milhão de euros pago.

| nome           | clube_br      | data       |   mi_eur |   pontos |   pontos_por_milhao |
|:---------------|:--------------|:-----------|---------:|---------:|--------------------:|
| Raphael Veiga  | Palmeiras     | 2017-01-01 |      1.3 |       34 |                26.2 |
| Marinho        | Santos        | 2019-05-25 |      1   |       19 |                19   |
| David Terans   | Athletico-PR  | 2021-05-22 |      1.1 |       19 |                17.3 |
| Eduardo Vargas | Atletico-MG   | 2020-11-09 |      1.2 |       16 |                13.9 |
| Alan Patrick   | Internacional | 2022-04-11 |      2   |       22 |                11   |
| Dudu           | Palmeiras     | 2015-01-11 |      3   |       27 |                 9   |
| Eduardo Sasha  | Atletico-MG   | 2020-08-17 |      1.5 |       12 |                 8   |
| Stiven Mendoza | Santos        | 2023-01-01 |      1   |        7 |                 7   |
| Murilo         | Palmeiras     | 2022-01-19 |      2.2 |       15 |                 6.8 |
| Keno           | Atletico-MG   | 2020-07-01 |      2.2 |       15 |                 6.8 |

**Palmeiras:**

| nome              | data       |   mi_eur |   pontos |   pontos_por_milhao |
|:------------------|:-----------|---------:|---------:|--------------------:|
| Raphael Veiga     | 2017-01-01 |      1.3 |       34 |                26.2 |
| Dudu              | 2015-01-11 |      3   |       27 |                 9   |
| Murilo            | 2022-01-19 |      2.2 |       15 |                 6.8 |
| Bruno Henrique    | 2017-06-21 |      3.5 |       15 |                 4.3 |
| Zé Rafael         | 2019-01-01 |      3   |        7 |                 2.3 |
| Rony              | 2020-02-21 |      6   |       11 |                 1.8 |
| Richard Ríos      | 2023-03-28 |      1.4 |        2 |                 1.4 |
| Maurício          | 2024-07-10 |     10.5 |        9 |                 0.9 |
| Marlon Freitas    | 2026-01-04 |      5.1 |        4 |                 0.8 |
| Erik              | 2016-01-01 |      3   |        2 |                 0.7 |
| Luan              | 2017-04-02 |      3   |        2 |                 0.7 |
| Vitor Roque       | 2025-02-28 |     25.5 |       14 |                 0.5 |
| Lucas Evangelista | 2025-03-14 |      4   |        2 |                 0.5 |
| Jhon Arias        | 2026-02-07 |     25   |        7 |                 0.3 |
| Artur             | 2023-03-31 |      8   |        2 |                 0.2 |
| Paulinho          | 2025-01-01 |     18   |        2 |                 0.1 |
| Bruno Rodrigues   | 2024-01-01 |      4.6 |        0 |                 0   |
| Caio Paulista     | 2024-01-05 |      3.4 |        0 |                 0   |
| Emiliano Martínez | 2025-01-24 |      7.2 |        0 |                 0   |
| Matheus Fernandes | 2019-01-01 |      4   |        0 |                 0   |
| Carlos Eduardo    | 2019-01-01 |      5.5 |        0 |                 0   |
| Arthur Cabral     | 2019-01-01 |      1.3 |        0 |                 0   |
| Micael            | 2025-02-22 |      4.8 |        0 |                 0   |
| Juninho           | 2017-05-16 |      3   |        0 |                 0   |
| Khellven          | 2025-08-05 |      6   |        0 |                 0   |
| Carlos Miguel     | 2025-08-19 |      5.5 |        0 |                 0   |
| Andreas Pereira   | 2025-08-29 |     10   |        0 |                 0   |
| Alexander Barboza | 2026-07-01 |      3.4 |        0 |                 0   |
