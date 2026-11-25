# Fontes de estatística por jogador (busca de 23/11/2026)

Busca feita em quatro frentes, ao mesmo tempo: GitHub, bases abertas (Hugging Face, Zenodo, Figshare, Dataverse,
Mendeley), trabalhos acadêmicos e provedores/sites abertos. Regras: sem criar conta, sem furar bloqueio, respeitando
robots.txt e termos de uso. Dados baixados ficam em `data/raw/externos/<fonte>` (não versionados).

## O que entrou no projeto

| Anos | Fonte | Medidas por jogador | Jogadores ligados | Licença |
|---|---|---|---|---|
| 2014–2026 (sem 2021) | Cartola FC, repositório [caRtola](https://github.com/henriquepgomide/caRtola) | desarmes, finalizações (no alvo, fora, trave), faltas cometidas e sofridas, defesas, impedimentos; passe errado só até 2019 | 574 a 676 por ano | MIT |
| 2024 | FBref, repositórios [azziromulo/Soccer-analytics](https://github.com/azziromulo/Soccer-analytics) e [eduardopfbp/Brasileirao-PlayerStats](https://github.com/eduardopfbp/Brasileirao-PlayerStats) | por jogo: passes e conduções progressivas, dribles, desarmes, interceptações, bloqueios, xG, xA, ações que geram chute | 307 (900+ min) | não declarada |
| 2026 (até 13/10) | Sofascore, repositório [wiUl/scrapping-brasileirao-sofascore](https://github.com/wiUl/scrapping-brasileirao-sofascore) | totais da temporada: nota, passes (certos, decisivos, último terço), lançamentos, cruzamentos, dribles, desarmes, interceptações, cortes, duelos aéreos e no chão, erros que viraram gol, gols evitados | 226 (600+ min) | não declarada |
| 2006–2026 | ESPN (já tínhamos) | gols, assistências (desde 2014), chutes, faltas, cartões, defesas, minutos, posição no jogo | todos | — |

## Coleta autorizada (24/11/2026)

FotMob, Cartola FC e Transfermarkt autorizaram por e-mail a coleta para uso pessoal (ver `docs/autorizacoes/`).

| Fonte | Script | O que traz | Ritmo |
|---|---|---|---|
| FotMob | `coletar_fotmob.py` | por jogador e jogo, 2020–2026: nota, minutos, xG, xA, xGOT, chutes, passes (certos, decisivos, último terço, quebra de linha), toques, dribles, cruzamentos, lançamentos, desarmes, interceptações, cortes, bloqueios, recuperações, duelos (chão e aéreo), faltas, defesas, gols evitados; mapa de chutes com xG nos anos recentes | 1 consulta por jogo, pausa de 3 s, no máximo 400 jogos por dia; para em 403/429 |
| Cartola FC | `coletar_cartola.py` | scouts de cada rodada encerrada (o mesmo do caRtola, mas sem esperar o repositório) | 1 consulta por rodada nova |
| Transfermarkt | `coletar_transfermarkt.py` | lesionados atuais da liga, guardados por data | 1 página por atualização |

Todos rodam dentro do `atualizar.py`. O histórico do FotMob (2020–2025) entra aos poucos:

    .venv/bin/python scripts/coletar_fotmob.py 2025 2024 2023 2022 2021 2020

(cada execução respeita o limite do dia e continua de onde parou). Ao mostrar gráficos, citar FotMob, Cartola FC e
Transfermarkt como fontes.

## Dados extras das fontes autorizadas (24/11/2026)

| Fonte | O que passou a ser guardado | Arquivo | Observação |
|---|---|---|---|
| FotMob | por jogo: árbitro, público, estádio (capacidade, gramado), técnicos, formações, craque do jogo, estatística de time (posse, xG de jogada e de bola parada, chutes, passes, duelos, defesa, disciplina) | `data/processed/fotmob_jogos.csv` | jogos novos já vêm assim; os baixados antes são completados aos poucos, dentro do limite de 400 por dia |
| FotMob | eventos com minuto: gols, cartões (com motivo), substituições (quem entra e quem sai, se saiu lesionado), VAR (decisão) | `data/processed/fotmob_eventos.csv` | idem |
| FotMob | posição de cada titular em campo (profundidade e largura) | `data/processed/fotmob_posicoes.csv` | usada para separar volante e meia no índice |
| Cartola FC | situação de cada jogador antes da rodada: provável, dúvida, suspenso, contundido; preço e média | `data/processed/cartola_status.csv` | uma foto por rodada, refeita se tiver mais de 6 h |

Olhado e não usado:
- Transfermarkt, página de suspensões: lista os jogadores com cartões acumulados (pendurados), não os suspensos. A
  situação do Cartola já traz suspensos e contundidos.
- FotMob "momento do jogo" (pressão minuto a minuto): guardado no bruto, ainda sem uso.

Ideias para as próximas etapas: Série B, Copa do Brasil e Libertadores no FotMob (mesmo formato; pedem mais consultas,
então entram depois do histórico da Série A); efeito do árbitro e do público no mando; troca de técnico e desempenho.

## Cobertura resultante

| Ano | Básico (ESPN) | Desarmes e finalizações (Cartola) | Passes, duelos, dribles, xG |
|---|---|---|---|
| 2006–2013 | sim | não | não |
| 2014–2019 | sim | sim | não |
| 2020 | sim | sim | sim (FotMob, em coleta) |
| 2021 | sim | não (o repositório só tem JSON bruto desse ano) | sim (FotMob, em coleta) |
| 2022–2023 | sim | sim | sim (FotMob, em coleta) |
| 2024 | sim | sim | sim (FBref, temporada inteira; FotMob, em coleta) |
| 2025 | sim | sim | sim (FotMob, em coleta) |
| 2026 | sim | sim (API do Cartola, rodada a rodada) | sim (FotMob, todos os jogos; Sofascore até 13/10) |

## Amostras pequenas (entraram na base própria em 23/11)

- [Chucks90/football-sofascore-data](https://huggingface.co/datasets/Chucks90/football-sofascore-data) (Hugging Face): Sofascore por temporada, ~100 melhores do Brasileirão em 2024, 2025 e 2026 (até agosto). O clube no arquivo é o atual, então a ligação usa o nome no ano. Sem licença.
- [lucasscalioni/scraper-whoscored-brasileirao](https://github.com/lucasscalioni/scraper-whoscored-brasileirao): WhoScored 2025 por jogo, só 3 jogos no arquivo processado. Entra como `_amostra`. Sem licença.
- [LuisTurra/brasileirao_xg_model](https://github.com/LuisTurra/brasileirao_xg_model): 802 chutes com xG do Sofascore, 30 jogos de 2025, sem clube. Entra como `_amostra`. Sem licença.

## Base própria (`scripts/base_jogadores.py`)

Todas as fontes acima viram uma tabela só no banco (`estat_ext`), com nomes de medida padronizados e totais da
temporada. A view `estat_jogador` escolhe, para cada jogador, ano e medida, a fonte de maior prioridade (tabela
`fonte_ext`) e traz os minutos daquela fonte, para o "por 90" não misturar fontes que param em datas diferentes.
Medidas `_amostra` ficam fora da view, mas continuam na tabela.

- O desarme do Cartola equivale a desarmes + interceptações das outras fontes, por isso se chama `desarmes_int`.
- Ligação de nomes: nome + clube, depois sobrenome ou primeiro nome quando único. Um jogador nosso não recebe dois nomes
  do mesmo clube. O que não ligou vai para `data/processed/ligacoes_pendentes.csv`.
- Correções, versionadas no GitHub: `manual/ligacoes.csv` liga à mão um nome pendente; `manual/correcoes.csv`
  corrige um valor e vence qualquer fonte.
- Rodada a rodada: `scripts/atualizar_fontes.py` (dentro do `atualizar.py`) traz rodadas novas do caRtola e do wiUl
  só quando mudaram.

## O que não existe de graça e aberto

- Passes, dribles, duelos, xG e nota por jogador para 2014–2023 e 2025: não há base aberta.
- StatsBomb, Wyscout (público), Understat, Metrica e SkillCorner: não cobrem o Brasileirão.
- Arquivo da internet (Wayback Machine) com as páginas antigas do FBref: o servidor não respondeu daqui em 23/11. Mapeamento pendente (decisão do usuário: só mapear, sem baixar).

## Sites cujo único impedimento é o robots.txt ou os termos (para pedir autorização)

| Site | O que tem | Impedimento | Contato |
|---|---|---|---|
| FotMob (fotmob.com) | nota, passes, desarmes, xG, por jogo, anos recentes | robots.txt proíbe /api/ para robôs | formulário de suporte do site (não achei e-mail) |
| Cartola FC (api.cartola.globo.com) | scouts da rodada atual e de rodadas anteriores de 2026 | sem robots.txt; termos da Globo não lidos | central de ajuda do Cartola FC |
| Transfermarkt | gols, assistências, minutos, valores (sem passes) | robots.txt proíbe robô genérico; licença RSL | rodapé "Contato" do site |

## Sites e bases onde uma conta grátis liberaria acesso

| Site | O que a conta libera | Observação |
|---|---|---|
| Kaggle | download de datasets públicos (ex.: schiller/cartolafc, 2014–2017) | nenhum dataset com passes/xG do Brasileirão encontrado pela busca na web; pode haver algum só visível com login |
| FootyStats | API com plano grátis limitado; CSV de jogadores por temporada parece pago | site atrás de proteção anti-robô; não confirmado |
| API-Football | 100 consultas/dia grátis; estatística por jogador por jogo | o usuário preferiu não criar conta (21/11) |
