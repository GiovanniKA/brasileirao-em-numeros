"""Base própria de estatística por jogador: junta todas as fontes num formato único e aplica as correções manuais.

Cada fonte vira linhas (fonte, temporada, jogador_id, medida, valor) com nomes de medida padronizados e valores
TOTAIS da temporada (salvo nota e percentuais). Assim até amostras pequenas entram e se somam às grandes.

Tabelas no banco:
- fonte_ext: o que é cada fonte (anos, nível, licença, prioridade).
- estat_ext: tudo o que veio das fontes, ligado ou não ao nosso jogador_id.
- estat_jogador (view): para cada jogador, temporada e medida, o valor da fonte de maior prioridade.
- ligacao_pendente: nomes que não ligamos a nenhum jogador (para revisar em manual/ligacoes.csv).

Arquivos versionados que alimentam e corrigem a base (o resto de data/ é regenerável):
- manual/ligacoes.csv: fonte, temporada, nome_fonte, clube_fonte, jogador_id (liga à mão um nome que falhou).
- manual/correcoes.csv: temporada, jogador_id, medida, valor, motivo (vence qualquer fonte).
"""
import ast
import json
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cartola import ler_ano  # noqa: E402
from externos import chave, ligar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "data" / "raw" / "externos"
MAN = ROOT / "manual"
OUT = ROOT / "data" / "processed"

# fonte: (prioridade, anos, nível, licença, descrição) -- prioridade menor vence
FONTES = {
    "manual": (0, "qualquer", "correção", "própria", "correções feitas à mão (manual/correcoes.csv)"),
    "fotmob": (1, "2020-2026, todos os jogos", "jogo", "uso pessoal autorizado (24/11/2026)", "fotmob.com (coletar_fotmob.py)"),
    "sofascore_wiul": (1.5, "2026 até 13/10", "temporada", "não declarada", "github.com/wiUl/scrapping-brasileirao-sofascore"),
    "fbref_azzi": (2, "2024", "jogo", "não declarada", "github.com/azziromulo/Soccer-analytics (padrão FBref)"),
    "sofascore_chucks90": (3, "2024-2026, ~100 por ano", "temporada", "não declarada", "huggingface.co/datasets/Chucks90/football-sofascore-data"),
    "whoscored_scalioni": (4, "2025, poucos jogos", "jogo", "não declarada", "github.com/lucasscalioni/scraper-whoscored-brasileirao"),
    "xg_turra": (5, "2025, ~30 jogos", "chute", "não declarada", "github.com/LuisTurra/brasileirao_xg_model (xG do Sofascore)"),
    "cartola": (6, "2014-2026 sem 2021", "rodada", "MIT", "github.com/henriquepgomide/caRtola"),
}
MEDIA = {"nota", "passe_pct", "aereos_pct", "duelos_pct"}  # medidas que não são totais
# Regras da view estat_jogador: medidas "_amostra" ficam de fora; vence a fonte de menor prioridade; minutos_fonte
# vem junto para que o "por 90" use sempre os minutos da mesma fonte (as fontes param em datas diferentes).


def longo(df: pd.DataFrame, fonte: str, mapa: dict) -> pd.DataFrame:
    """df com nome, clube, temporada, jogador_id e colunas de origem -> formato longo com medidas padronizadas."""
    base = df[["nome", "clube", "temporada", "jogador_id"]]
    partes = []
    for medida, col in mapa.items():
        v = col(df) if callable(col) else df[col]
        partes.append(base.assign(medida=medida, valor=pd.to_numeric(v, errors="coerce")))
    out = pd.concat(partes, ignore_index=True).dropna(subset=["valor"])
    return out.rename(columns={"nome": "nome_fonte", "clube": "clube_fonte"}).assign(fonte=fonte)


def ligar_ano(df: pd.DataFrame, nossos: pd.DataFrame, ano: int) -> pd.Series:
    """nome + clube; se falhar, nome exato quando é único entre todos os jogadores do ano."""
    n = nossos[nossos.temporada == ano]
    j = ligar(df, n)
    unico = n.assign(k=n.nome.map(chave)).groupby("k").jogador_id.agg(lambda s: s.iloc[0] if s.nunique() == 1 else None)
    return j.where(j.notna(), df.nome.map(lambda x: unico.get(chave(x))))


def clube(n) -> str | None:
    from cartola import CLUBE
    from externos import CLUBES
    if not isinstance(n, str):
        return None
    n = CLUBES.get(n, n)
    return {"Sport Recife": "Sport", "Atletico Mineiro": "Atletico-MG", "RB Bragantino": "Bragantino"}.get(n) or CLUBE.get(chave(n), n)


def cartola(nossos) -> pd.DataFrame:
    id_clube, partes = {}, []
    clubes = set(nossos.clube)
    for ano in range(2014, 2027):
        d = ler_ano(ano, id_clube)
        if d is None:
            continue
        from cartola import nome_clube
        d["clube"] = d.clube_nome.map(lambda n: nome_clube(n, clubes) if isinstance(n, str) else None)
        d["jogador_id"] = ligar(d, nossos[nossos.temporada == ano])
        partes.append(d)
    d = pd.concat(partes, ignore_index=True)
    # o DS do Cartola equivale a desarmes + interceptações das outras fontes (médias 17,2 x 15,1 no Sofascore 2026)
    return longo(d, "cartola", {"desarmes_int": "DS", "faltas_cometidas": "FC", "faltas_sofridas": "FS", "impedimentos": "I", "defesas": "DE",
                                "passes_errados": lambda x: x.PE.where(x.temporada <= 2019), "chutes_sem_gol": lambda x: x.FD + x.FF + x.FT,
                                "chutes_trave": "FT"})


def sofascore26(nossos) -> pd.DataFrame:
    s = pd.read_csv(EXT / "sofascore26" / "brasileirao_2026_player_stats.csv").copy()
    d = s.assign(nome=s.player_name, clube=s.team_name.map(clube), temporada=2026)
    d["jogador_id"] = ligar_ano(d, nossos, 2026)
    return longo(d, "sofascore_wiul", {
        "minutos": "minutesPlayed", "jogos": "appearances", "titular": "matchesStarted", "gols": "goals", "assistencias": "assists",
        "xg": "expectedGoals", "xa": "expectedAssists", "chutes": "totalShots", "chutes_alvo": "shotsOnTarget", "grandes_chances_criadas": "bigChancesCreated",
        "grandes_chances_perdidas": "bigChancesMissed", "passes_certos": "accuratePasses", "passes": "totalPasses", "passes_decisivos": "keyPasses",
        "passes_ultimo_terco": "accurateFinalThirdPasses", "lancamentos_certos": "accurateLongBalls", "lancamentos": "totalLongBalls",
        "cruzamentos_certos": "accurateCrosses", "cruzamentos": "totalCross", "dribles_certos": "successfulDribbles", "dribles": "totalContest",
        "desarmes": "tackles", "interceptacoes": "interceptions", "cortes": "clearances", "bloqueios": "outfielderBlocks", "recuperacoes": "ballRecovery",
        "aereos_ganhos": "aerialDuelsWon", "aereos_perdidos": "aerialLost", "duelos_ganhos": "totalDuelsWon", "duelos_perdidos": "duelLost",
        "driblado": "dribbledPast", "perdas": "possessionLost", "toques": "touches", "faltas_cometidas": "fouls", "faltas_sofridas": "wasFouled",
        "impedimentos": "offsides", "erros_gol": "errorLeadToGoal", "erros_chute": "errorLeadToShot", "defesas": "saves", "gols_sofridos": "goalsConceded",
        "gols_evitados": "goalsPrevented", "jogos_sem_sofrer": "cleanSheet", "nota": "rating", "passe_pct": "accuratePassesPercentage"})


def fbref24(nossos) -> pd.DataFrame:
    a = pd.read_csv(EXT / "fbref24_azzi" / "database_players")
    a = a.assign(nome=a.Jogador, clube=a.Time.map(clube), temporada=2024)
    num = ["Min.", "Gols", "Assis.", "TC", "CaG", "Contatos", "Div", "Crts", "Bloqueios", "xG", "npxG", "xAG", "SCA", "GCA", "Cmp", "Att", "PrgP", "PrgC", "Tent", "Suc"]
    t = a.groupby(["nome", "clube", "temporada"])[num].sum().reset_index().assign(jogos=a.groupby(["nome", "clube"]).size().values)
    t["jogador_id"] = ligar_ano(t, nossos, 2024)
    return longo(t, "fbref_azzi", {"minutos": "Min.", "jogos": "jogos", "gols": "Gols", "assistencias": "Assis.", "chutes": "TC", "chutes_alvo": "CaG",
                                   "toques": "Contatos", "desarmes": "Div", "interceptacoes": "Crts", "bloqueios": "Bloqueios", "xg": "xG", "xg_sem_pen": "npxG",
                                   "xa": "xAG", "acoes_chute": "SCA", "acoes_gol": "GCA", "passes_certos": "Cmp", "passes": "Att", "passes_prog": "PrgP",
                                   "conducoes_prog": "PrgC", "dribles": "Tent", "dribles_certos": "Suc"})


def chucks90(nossos) -> pd.DataFrame:
    r = pd.DataFrame(json.load(open(EXT / "chucks90" / "football_player_seasons.json"))["records"])
    r = r[r.league == "Brasileirao"].copy()
    r["temporada"] = 2000 + r.season.str[3:].astype(int)  # "24/25" = 2025 (o clube é o atual, não o da temporada)
    r = r.assign(nome=r.name, clube=r.club.map(clube))
    r["jogador_id"] = pd.concat([ligar_ano(g, nossos, ano) for ano, g in r.groupby("temporada")])
    n = r.nineties
    tot = lambda c: (lambda x: x[c] * n.loc[x.index])  # noqa: E731
    mapa = {k: tot(c) for k, c in {"gols": "gls90", "chutes": "sh90", "chutes_alvo": "sot90", "xg": "xg90", "assistencias": "ast90", "xa": "xa90",
                                    "passes_decisivos": "keypass90", "grandes_chances_criadas": "big_ch_created90", "passes_prog": "prog_pass90",
                                    "lancamentos_certos": "long_ball90", "cruzamentos_certos": "crs90", "dribles_certos": "dribble90", "toques": "touches90",
                                    "faltas_sofridas": "was_fouled90", "desarmes": "tkl90", "interceptacoes": "int90", "cortes": "clearances90",
                                    "bloqueios": "blocks90", "recuperacoes": "recoveries90", "duelos_ganhos": "duels_won90", "aereos_ganhos": "aerial_won90",
                                    "driblado": "dribbled_past90", "faltas_cometidas": "fls90", "impedimentos": "offsides90"}.items()}
    return longo(r, "sofascore_chucks90", {"minutos": lambda x: n * 90, **mapa, "nota": "rating", "passe_pct": "pass_pct",
                                           "aereos_pct": "aerial_won_pct", "duelos_pct": "duel_won_pct"})


def whoscored25(nossos) -> pd.DataFrame:
    w = pd.read_csv(EXT / "whoscored25" / "fEventosJogadores.csv")
    w = w.assign(nome=w.Name, clube=w.Time.map(clube), temporada=2025)
    num = ["Shots", "SoT", "KeyPasses", "AerialsWon", "Touches", "TackleWon", "Interception", "Clearance", "ShotBlocked", "Fouls", "PassCrossAccurate",
           "PassLongBallAccurate", "DribbleWon", "FoulGiven", "OffsideGiven", "Dispossessed"]
    t = w.groupby(["nome", "clube", "temporada"]).agg(**{c: (c, "sum") for c in num}, nota=("Rating", "mean"), jogos=("IdJogo", "nunique")).reset_index()
    t["jogador_id"] = ligar_ano(t, nossos, 2025)
    mapa = {"jogos": "jogos", "chutes": "Shots", "chutes_alvo": "SoT", "passes_decisivos": "KeyPasses", "aereos_ganhos": "AerialsWon",
                                           "toques": "Touches", "desarmes": "TackleWon", "interceptacoes": "Interception", "cortes": "Clearance",
                                           "bloqueios": "ShotBlocked", "faltas_cometidas": "Fouls", "faltas_sofridas": "FoulGiven", "cruzamentos_certos": "PassCrossAccurate",
                                           "lancamentos_certos": "PassLongBallAccurate", "dribles_certos": "DribbleWon", "impedimentos": "OffsideGiven",
                                           "perdas": "Dispossessed", "nota": "nota"}
    return longo(t, "whoscored_scalioni", {k + "_amostra": v for k, v in mapa.items()})  # poucos jogos: fica fora da view


def xg_turra(nossos) -> pd.DataFrame:
    s = pd.read_csv(EXT / "xg_turra" / "shots_with_my_xG.csv")
    s["nome"] = s.player.map(lambda p: ast.literal_eval(p).get("name"))
    t = s.groupby("nome").agg(chutes=("xg", "size"), xg=("xg", "sum"), gols=("is_goal", "sum"), jogos=("match_id", "nunique")).reset_index()
    t = t.assign(clube=None, temporada=2025)  # temporada 2025 (README e SEASON_ID 72034); sem clube no arquivo
    t["jogador_id"] = ligar_ano(t, nossos, 2025)
    return longo(t, "xg_turra", {"chutes_amostra": "chutes", "xg_amostra": "xg", "gols_amostra": "gols", "jogos_amostra": "jogos"})


def fotmob(nossos) -> pd.DataFrame:
    f = pd.read_csv(OUT / "fotmob_jogador_jogo.csv", low_memory=False)
    f = f[f.minutes_played.fillna(0) > 0]
    f = f.assign(nome=f.nome, clube=f.time.map(clube))
    soma = {"minutos": "minutes_played", "gols": "goals", "assistencias": "assists", "xg": "expected_goals__xg", "xgot": "expected_goals_on_target__xgot",
            "xg_sem_pen": "xg_non_penalty", "xa": "expected_assists__xa", "chutes": "total_shots", "chutes_alvo": "shots_on_target",
            "passes_certos": "accurate_passes", "passes": "accurate_passes_tent", "passes_decisivos": "chances_created",
            "passes_ultimo_terco": "passes_into_final_third", "passes_quebra_linha": "line_breaking_passes", "toques": "touches",
            "toques_area": "touches_in_opposition_box", "dribles_certos": "successful_dribbles", "dribles": "successful_dribbles_tent",
            "cruzamentos_certos": "accurate_crosses", "cruzamentos": "accurate_crosses_tent", "lancamentos_certos": "accurate_long_balls",
            "lancamentos": "accurate_long_balls_tent", "perdas": "dispossessed", "impedimentos": "offsides", "desarmes": "tackles", "bloqueios": "blocks",
            "cortes": "clearances", "interceptacoes": "interceptions", "recuperacoes": "recoveries", "driblado": "dribbled_past",
            "duelos_ganhos": "duels_won", "duelos_perdidos": "duels_lost", "aereos_ganhos": "aerial_duels_won", "aereos": "aerial_duels_won_tent",
            "faltas_sofridas": "was_fouled", "faltas_cometidas": "fouls_committed", "defesas": "saves", "gols_sofridos": "goals_conceded",
            "gols_evitados": "goals_prevented", "acoes_defensivas": "defensive_actions"}
    soma = {k: v for k, v in soma.items() if v in f}
    for c in soma.values():
        f[c] = pd.to_numeric(f[c], errors="coerce")
    t = f.groupby(["nome", "clube", "temporada"]).agg(**{k: (v, "sum") for k, v in soma.items()}, nota=("fotmob_rating", "mean"),
                                                     jogos=("jogo_id", "nunique")).reset_index()
    t["jogador_id"] = pd.concat([ligar_ano(g, nossos, ano) for ano, g in t.groupby("temporada")])
    return longo(t, "fotmob", {k: k for k in [*soma, "nota", "jogos"]})


def manual_ligacoes(d: pd.DataFrame) -> pd.DataFrame:
    p = MAN / "ligacoes.csv"
    if not p.exists():
        return d
    m = pd.read_csv(p).dropna(subset=["jogador_id"])
    m = m.assign(k=m.nome_fonte.map(chave)).set_index(["fonte", "temporada", "k"]).jogador_id.to_dict()
    kk = list(zip(d.fonte, d.temporada, d.nome_fonte.map(chave)))
    fixo = pd.Series([m.get(k) for k in kk], index=d.index)
    return d.assign(jogador_id=fixo.where(fixo.notna(), d.jogador_id))


def main():
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))
    nossos = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                            WHERE t.minutos > 0""", con)
    leitores = [fotmob, cartola, sofascore26, fbref24, chucks90, whoscored25, xg_turra]
    partes = []
    for f in leitores:
        try:
            partes.append(f(nossos))
        except FileNotFoundError as e:
            print(f"{f.__name__}: arquivo ausente ({e.filename}), fonte pulada")
    d = manual_ligacoes(pd.concat(partes, ignore_index=True))
    if (OUT / "fotmob_chutes.csv").exists():  # mapa de chutes com xG (FotMob), para consultas
        pd.read_csv(OUT / "fotmob_chutes.csv").to_sql("chute_fotmob", con, if_exists="replace", index=False)
    di = d[d.medida.isin(["desarmes", "interceptacoes"]) & (d.fonte != "cartola")]
    di = di.groupby(["fonte", "temporada", "nome_fonte", "clube_fonte"], dropna=False).agg(jogador_id=("jogador_id", "first"), valor=("valor", "sum"),
                                                                                         n=("medida", "nunique")).reset_index()
    d = pd.concat([d, di[di.n == 2].drop(columns="n").assign(medida="desarmes_int")], ignore_index=True)
    if (MAN / "correcoes.csv").exists():
        c = pd.read_csv(MAN / "correcoes.csv")
        d = pd.concat([d, c.assign(fonte="manual", nome_fonte=None, clube_fonte=None)[d.columns.intersection(c.columns.tolist() + ["fonte", "nome_fonte", "clube_fonte"])]],
                      ignore_index=True)
    d["jogador_id"] = pd.to_numeric(d.jogador_id, errors="coerce").astype("Int64")
    d = d[["fonte", "temporada", "jogador_id", "nome_fonte", "clube_fonte", "medida", "valor"]]

    fontes = pd.DataFrame([(k, *v) for k, v in FONTES.items()], columns=["fonte", "prioridade", "anos", "nivel", "licenca", "descricao"])
    con.execute("DROP VIEW IF EXISTS estat_jogador")
    fontes.to_sql("fonte_ext", con, if_exists="replace", index=False)
    d.to_sql("estat_ext", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS ix_estat_ext ON estat_ext (jogador_id, temporada, medida)")
    con.execute("""CREATE VIEW estat_jogador AS
        SELECT jogador_id, temporada, medida, valor, fonte, minutos_fonte FROM (
          SELECT e.*, m.valor AS minutos_fonte, ROW_NUMBER() OVER (PARTITION BY e.jogador_id, e.temporada, e.medida ORDER BY f.prioridade) AS r
          FROM estat_ext e JOIN fonte_ext f USING (fonte)
          LEFT JOIN estat_ext m ON m.fonte = e.fonte AND m.temporada = e.temporada AND m.jogador_id = e.jogador_id AND m.medida = 'minutos'
          WHERE e.jogador_id IS NOT NULL AND e.medida NOT LIKE '%_amostra') WHERE r = 1""")
    pend = (d[d.jogador_id.isna() & (d.fonte != "manual")].groupby(["fonte", "temporada", "nome_fonte", "clube_fonte"], dropna=False)
            .size().rename("linhas").reset_index())
    pend.to_sql("ligacao_pendente", con, if_exists="replace", index=False)
    pend.assign(jogador_id=None).to_csv(OUT / "ligacoes_pendentes.csv", index=False)
    con.commit()

    lig = d[d.fonte != "manual"].drop_duplicates(["fonte", "temporada", "nome_fonte", "clube_fonte"])
    r = lig.groupby(["fonte", "temporada"]).agg(jogadores=("nome_fonte", "size"), ligados=("jogador_id", lambda s: s.notna().sum()))
    r["pct"] = (100 * r.ligados / r.jogadores).round()
    print(r.to_string())
    print(f"{len(d)} linhas em estat_ext; {len(pend)} nomes sem ligação em data/processed/ligacoes_pendentes.csv")


if __name__ == "__main__":
    main()
