"""Estatística detalhada por jogador vinda de repositórios públicos (dados de terceiros, sem licença declarada: uso pessoal).

- 2026: totais da temporada do Sofascore (github.com/wiUl/scrapping-brasileirao-sofascore), coleta do autor até ~13/10/2026.
- 2024: uma linha por jogador e jogo no padrão do FBref (github.com/azziromulo/Soccer-analytics; o de eduardopfbp é igual e menor).

Liga cada jogador ao nosso jogador_id (nome sem acento + clube), usa o nosso papel tático (historias.py) e calcula um
índice detalhado 0-100 por papel: média ponderada dos percentis por 90 minutos contra os do mesmo papel.
Saídas: data/processed/painel/detalhe.csv (uma linha por jogador e ano, 2024 e 2026).
"""
import os
import sqlite3
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "data" / "raw" / "externos"
OUT = ROOT / "data" / "processed" / "painel"
CLUBES = {"Athletico": "Athletico-PR", "Athletico Paranaense": "Athletico-PR", "Red Bull Bragantino": "Bragantino", "São Paulo": "Sao Paulo",
          "Atlético Mineiro": "Atletico-MG", "Atlético Goianiense": "Atletico-GO", "Botafogo": "Botafogo-RJ", "Botafogo (RJ)": "Botafogo-RJ",
          "Vitória": "Vitoria", "Grêmio": "Gremio", "Vasco da Gama": "Vasco", "Criciúma": "Criciuma", "Cuiabá": "Cuiaba"}
MIN_MIN = 600  # minutos mínimos no arquivo para entrar no índice detalhado

# medida (por 90, salvo % e nota) -> peso; negativo = quanto menor, melhor
PESOS26 = {
    "Zagueiro": {"aereos_g": 1.5, "aereos_pct": 1, "desarmes_int": 1.5, "cortes": 1, "duelos_pct": 1, "passe_pct": 0.75, "lancamentos": 0.5, "driblado": -1, "erros": -1.5, "nota": 1},
    "Lateral": {"passes_decisivos": 1, "cruzamentos_certos": 1, "xa": 1, "desarmes_int": 1, "dribles": 0.75, "duelos_pct": 0.75, "driblado": -1, "erros": -1, "nota": 1},
    "Volante": {"desarmes_int": 1.5, "recuperacoes": 1, "passe_pct": 1, "passes_campo_ataque": 1, "duelos_pct": 1, "lancamentos": 0.5, "perdas": -0.5, "erros": -1, "nota": 1},
    "Meia": {"passes_decisivos": 1.5, "xa": 1.5, "grandes_chances": 1, "dribles": 1, "passes_ultimo_terco": 1, "gols": 1, "perdas": -0.5, "nota": 1},
    "Atacante": {"gols_sem_pen": 1.5, "xg": 1, "no_alvo": 0.75, "dribles": 0.75, "passes_decisivos": 0.5, "grandes_chances": 0.5, "aereos_g": 0.5, "chances_perdidas": -0.5, "nota": 1},
    "Goleiro": {"gols_evitados": 2, "defesas_pct": 1, "saidas": 0.5, "lancamentos_pct": 0.5, "erros": -1.5, "nota": 1},
}
PESOSFM = {  # FotMob, todos os jogos (2020 em diante; o mapa de chutes e o xG existem nos anos recentes)
    "Zagueiro": {"aereos_g": 1.5, "aereos_pct": 1, "desarmes_int": 1.5, "cortes": 1, "duelos_pct": 1, "passe_pct": 0.75, "quebra_linha": 0.75, "driblado": -1, "nota": 1},
    "Lateral": {"passes_decisivos": 1, "cruzamentos_certos": 1, "xa": 1, "desarmes_int": 1, "dribles": 0.75, "passes_ultimo_terco": 0.75, "duelos_pct": 0.75, "driblado": -1, "nota": 1},
    "Volante": {"desarmes_int": 1.5, "recuperacoes": 1, "passe_pct": 1, "quebra_linha": 1, "passes_ultimo_terco": 0.75, "duelos_pct": 1, "perdas": -0.5, "nota": 1},
    "Meia": {"passes_decisivos": 1.5, "xa": 1.5, "dribles": 1, "passes_ultimo_terco": 1, "toques_area": 0.75, "gols": 0.75, "perdas": -0.5, "nota": 1},
    "Atacante": {"xg_sem_pen": 1.5, "gols": 1, "no_alvo": 0.75, "toques_area": 0.75, "dribles": 0.75, "passes_decisivos": 0.5, "aereos_g": 0.5, "nota": 1},
    "Goleiro": {"gols_evitados": 2, "defesas_pct": 1, "lancamentos_pct": 0.5, "nota": 1},
}
PESOS24 = {
    "Zagueiro": {"desarmes_int": 1.5, "bloqueios": 1, "passe_pct": 1, "passes_prog": 1, "conducoes_prog": 0.5},
    "Lateral": {"passes_prog": 1, "conducoes_prog": 1, "xa": 1, "acoes_chute": 1, "desarmes_int": 1, "dribles": 0.5},
    "Volante": {"desarmes_int": 1.5, "passes_prog": 1.5, "passe_pct": 1, "conducoes_prog": 0.75, "bloqueios": 0.5},
    "Meia": {"acoes_chute": 1.5, "xa": 1.5, "passes_prog": 1, "conducoes_prog": 1, "dribles": 1, "xg": 0.75},
    "Atacante": {"xg_sem_pen": 1.5, "gols": 1, "acoes_chute": 1, "xa": 0.75, "conducoes_prog": 0.75, "dribles": 0.75},
    "Goleiro": {"passe_pct": 1, "passes_prog": 0.5},
}


def chave(nome) -> str:
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace("-", " ").replace(".", " ").replace("'", " ").split())


def ligar(df: pd.DataFrame, nossos: pd.DataFrame) -> pd.Series:
    """jogador_id pelo nome completo + clube; senão pelo último sobrenome + clube quando é único."""
    n = nossos.assign(k=nossos.nome.map(chave))
    exato = n.drop_duplicates(["k", "clube"]).set_index(["k", "clube"]).jogador_id
    ult = n.assign(u=n.k.str.split().str[-1]).groupby(["u", "clube"]).jogador_id.agg(lambda s: s.iloc[0] if s.nunique() == 1 else None)
    pri = n.assign(p=n.k.str.split().str[0]).groupby(["p", "clube"]).jogador_id.agg(lambda s: s.iloc[0] if s.nunique() == 1 else None)
    um = n[n.k.str.split().str.len() == 1].groupby(["k", "clube"]).jogador_id.first()  # nosso nome tem uma palavra ("Cédric")
    out, exata = [], []
    for nome, clube in zip(df.nome, df.clube):
        k = chave(nome)
        j = exato.get((k, clube))
        exata.append(j is not None)
        if j is None and k:
            j = ult.get((k.split()[-1], clube)) or (pri.get((k.split()[0], clube)) if len(k.split()) == 1 else um.get((k.split()[0], clube)))
        out.append(j)
    # um jogador nosso só pode receber um nome por clube: se dois nomes caíram nele, fica o de nome exato (ou nenhum)
    r = pd.DataFrame({"j": out, "c": list(df.clube), "e": exata}, index=df.index)
    dup = r.j.notna() & r.duplicated(["j", "c"], keep=False)
    tem_exato = r[dup].groupby(["j", "c"]).e.transform("any")
    r.loc[dup[dup].index[~r.loc[dup, "e"].values | ~tem_exato.values], "j"] = None
    return pd.Series([None if pd.isna(x) else int(x) for x in r.j], index=df.index, dtype=object)


def indice(d: pd.DataFrame, pesos: dict) -> pd.DataFrame:
    d = d.copy()
    d["indice_det"] = np.nan
    for f, mt in pesos.items():
        sel = d.funcao == f
        if sel.sum() < 5:
            continue
        pc = sum(abs(w) * (d.loc[sel, k].rank(pct=True) if w > 0 else 1 - d.loc[sel, k].rank(pct=True)).fillna(0.5) for k, w in mt.items())
        d.loc[sel, "indice_det"] = (100 * pc / sum(abs(w) for w in mt.values())).round()
        for k, w in mt.items():  # percentis (maior = melhor) para o radar
            r = d.loc[sel, k].rank(pct=True)
            d.loc[sel, "p_" + k] = (100 * (r if w > 0 else 1 - r)).round()
    return d


def sofascore(nossos, papel) -> pd.DataFrame:
    s = pd.read_csv(EXT / "sofascore26" / "brasileirao_2026_player_stats.csv")
    s = s.assign(nome=s.player_name, clube=s.team_name.map(lambda t: CLUBES.get(t, t)), minutos=s.minutesPlayed)
    m90 = s.minutos.clip(lower=1) / 90
    g = lambda c: s[c].fillna(0)
    d = pd.DataFrame({"nome": s.nome, "clube": s.clube, "minutos": s.minutos, "nota": s.rating,
                      "gols": g("goals") / m90, "gols_sem_pen": (g("goals") - g("penaltyGoals")) / m90, "xg": g("expectedGoals") / m90, "xa": g("expectedAssists") / m90,
                      "no_alvo": g("shotsOnTarget") / m90, "grandes_chances": g("bigChancesCreated") / m90, "chances_perdidas": g("bigChancesMissed") / m90,
                      "passes_decisivos": g("keyPasses") / m90, "passes_ultimo_terco": g("accurateFinalThirdPasses") / m90, "passes_campo_ataque": g("accurateOppositionHalfPasses") / m90,
                      "passe_pct": s.accuratePassesPercentage, "lancamentos": g("accurateLongBalls") / m90, "lancamentos_pct": s.accurateLongBallsPercentage,
                      "cruzamentos_certos": g("accurateCrosses") / m90, "dribles": g("successfulDribbles") / m90,
                      "desarmes_int": (g("tackles") + g("interceptions")) / m90, "cortes": g("clearances") / m90, "recuperacoes": g("ballRecovery") / m90,
                      "aereos_g": g("aerialDuelsWon") / m90, "aereos_pct": s.aerialDuelsWonPercentage, "duelos_pct": s.groundDuelsWonPercentage,
                      "driblado": g("dribbledPast") / m90, "perdas": g("possessionLost") / m90, "erros": (g("errorLeadToGoal") * 3 + g("errorLeadToShot")) / m90,
                      "gols_evitados": g("goalsPrevented") / m90, "defesas_pct": 100 * g("saves") / (g("saves") + g("goalsConceded")).replace(0, np.nan),
                      "saidas": (g("highClaims") + g("successfulRunsOut")) / m90, "erros_gol": g("errorLeadToGoal"), "aereos_total": g("aerialDuelsWon"),
                      "desarmes_total": g("tackles"), "passes_decisivos_total": g("keyPasses")})
    d["temporada"], d["fonte"] = 2026, "Sofascore (até 13/10/2026)"
    d["jogador_id"] = ligar(d, nossos[nossos.temporada == 2026])
    d["funcao"] = [papel.get((j, 2026)) for j in d.jogador_id]
    d = d[d.funcao.notna() & (d.minutos >= MIN_MIN)]
    return indice(d, PESOS26)


def fbref24(nossos, papel) -> pd.DataFrame:
    a = pd.read_csv(EXT / "fbref24_azzi" / "database_players")
    a["clube"] = a.Time.map(lambda t: CLUBES.get(t, t))
    num = ["Min.", "Gols", "Assis.", "PB", "Div", "Crts", "Bloqueios", "xG", "npxG", "xAG", "SCA", "GCA", "Cmp", "Att", "PrgP", "Conduções", "PrgC", "Tent", "Suc"]
    t = a.groupby(["Jogador", "clube"])[num].sum().reset_index()
    m90 = t["Min."].clip(lower=1) / 90
    d = pd.DataFrame({"nome": t.Jogador, "clube": t.clube, "minutos": t["Min."], "gols": t.Gols / m90, "xg": t.xG / m90, "xg_sem_pen": t.npxG / m90, "xa": t.xAG / m90,
                      "acoes_chute": t.SCA / m90, "desarmes_int": (t.Div + t.Crts) / m90, "bloqueios": t.Bloqueios / m90, "passe_pct": 100 * t.Cmp / t.Att.replace(0, np.nan),
                      "passes_prog": t.PrgP / m90, "conducoes_prog": t.PrgC / m90, "dribles": t.Suc / m90, "dribles_tent": t.Tent / m90})
    d["temporada"], d["fonte"] = 2024, "FBref (temporada completa)"
    d["jogador_id"] = ligar(d, nossos[nossos.temporada == 2024])
    d["funcao"] = [papel.get((j, 2024)) for j in d.jogador_id]
    d = d[d.funcao.notna() & (d.minutos >= 900)]
    return indice(d, PESOS24)


def fotmob_medidas(con) -> pd.DataFrame:
    """Medidas por 90 do FotMob por jogador e ano, já ligadas ao nosso jogador_id (usado aqui e no historias.py).
    Coluna jogos_liga: quantos jogos do ano o FotMob tem (para saber se a temporada está completa)."""
    arq = ROOT / "data" / "processed" / "fotmob_jogador_jogo.csv"
    if not arq.exists():
        return pd.DataFrame()
    f = pd.read_csv(arq, low_memory=False)
    f = f[f.minutes_played.fillna(0) > 0]
    f["clube"] = f.time.map(lambda t: {"RB Bragantino": "Bragantino", "Atlético-MG": "Atletico-MG"}.get(t, CLUBES.get(t, t)))
    num = lambda c: pd.to_numeric(f[c], errors="coerce").fillna(0) if c in f else 0  # noqa: E731
    for c in ["minutes_played", "goals", "expected_goals__xg", "xg_non_penalty", "expected_assists__xa", "shots_on_target", "chances_created", "passes_into_final_third",
              "line_breaking_passes", "accurate_passes", "accurate_passes_tent", "accurate_long_balls", "accurate_long_balls_tent", "accurate_crosses", "successful_dribbles",
              "touches_in_opposition_box", "tackles", "interceptions", "clearances", "recoveries", "aerial_duels_won", "aerial_duels_won_tent", "ground_duels_won",
              "ground_duels_won_tent", "dribbled_past", "dispossessed", "saves", "goals_conceded", "goals_prevented", "blocks"]:
        f[c] = num(c)
    f["nota_x_min"] = pd.to_numeric(f.fotmob_rating, errors="coerce") * f.minutes_played
    f["min_nota"] = f.minutes_played.where(f.fotmob_rating.notna(), 0)
    t = f.groupby(["temporada", "nome", "clube", "jogador_fm"]).sum(numeric_only=True).reset_index()
    m90 = t.minutes_played.clip(lower=1) / 90
    pct = lambda a, b: (100 * t[a] / t[b].replace(0, np.nan))  # noqa: E731
    d = pd.DataFrame({"temporada": t.temporada, "nome": t.nome, "clube": t.clube, "jogador_fm": t.jogador_fm, "minutos": t.minutes_played, "nota": t.nota_x_min / t.min_nota.replace(0, np.nan),
                      "gols": t.goals / m90, "xg": t.expected_goals__xg / m90, "xg_sem_pen": t.xg_non_penalty / m90, "xa": t.expected_assists__xa / m90,
                      "no_alvo": t.shots_on_target / m90, "passes_decisivos": t.chances_created / m90, "passes_ultimo_terco": t.passes_into_final_third / m90,
                      "quebra_linha": t.line_breaking_passes / m90, "passe_pct": pct("accurate_passes", "accurate_passes_tent"), "lancamentos": t.accurate_long_balls / m90,
                      "lancamentos_pct": pct("accurate_long_balls", "accurate_long_balls_tent"), "cruzamentos_certos": t.accurate_crosses / m90,
                      "dribles": t.successful_dribbles / m90, "toques_area": t.touches_in_opposition_box / m90, "desarmes_int": (t.tackles + t.interceptions) / m90,
                      "cortes": t.clearances / m90, "recuperacoes": t.recoveries / m90, "bloqueios": t.blocks / m90, "aereos_g": t.aerial_duels_won / m90,
                      "aereos_pct": pct("aerial_duels_won", "aerial_duels_won_tent"), "duelos_pct": pct("ground_duels_won", "ground_duels_won_tent"),
                      "driblado": t.dribbled_past / m90, "perdas": t.dispossessed / m90, "gols_evitados": t.goals_prevented / m90,
                      "defesas_pct": 100 * t.saves / (t.saves + t.goals_conceded).replace(0, np.nan)})
    d["fonte"] = "FotMob (todos os jogos)"
    d["jogos_liga"] = d.temporada.map(f.groupby("temporada").jogo_id.nunique())
    partes = []
    for ano, g in d.groupby("temporada"):
        nossos = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                                WHERE t.temporada = ? AND t.minutos > 0""", con, params=(int(ano),))
        partes.append(g.assign(jogador_id=ligar(g, nossos)))
    d = pd.concat(partes, ignore_index=True)
    return d[d.jogador_id.notna()].assign(jogador_id=lambda x: x.jogador_id.astype(int))


def fotmob(con, papel_ano) -> pd.DataFrame:
    """Índice detalhado do FotMob por papel (600+ minutos)."""
    d = fotmob_medidas(con)
    if d.empty:
        return d
    partes = []
    for ano, g in d.groupby("temporada"):
        papel = papel_ano(ano)[1]
        g = g.assign(funcao=[papel.get((j, ano)) for j in g.jogador_id])
        partes.append(indice(g[g.funcao.notna() & (g.minutos >= MIN_MIN)], PESOSFM))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()


def main():
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))
    nossos = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                            WHERE t.temporada IN (2024, 2026) AND t.minutos > 0""", con)
    ij = pd.read_sql("SELECT jogador_id, temporada, funcao, min FROM indice_jogador WHERE temporada IN (2024, 2026)", con)
    papel = ij.sort_values("min").drop_duplicates(["jogador_id", "temporada"], keep="last").set_index(["jogador_id", "temporada"]).funcao.to_dict()
    def papel_ano(ano):
        n = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                           WHERE t.temporada = ? AND t.minutos > 0""", con, params=(int(ano),))
        i = pd.read_sql("SELECT jogador_id, temporada, funcao, min FROM indice_jogador WHERE temporada = ?", con, params=(int(ano),))
        return n, i.sort_values("min").drop_duplicates(["jogador_id", "temporada"], keep="last").set_index(["jogador_id", "temporada"]).funcao.to_dict()

    fm = fotmob(con, papel_ano)
    anos_fm = set(fm.temporada) if len(fm) else set()
    # o FotMob cobre a temporada inteira; Sofascore e FBref ficam só nos anos que ele ainda não tem
    outros = [x for x in (sofascore(nossos, papel), fbref24(nossos, papel)) if not set(x.temporada) & anos_fm]
    d = pd.concat([fm, *outros], ignore_index=True)
    d["esquema"] = d.fonte.str.split().str[0].str.lower()
    d["jogador_id"] = d.jogador_id.astype(int)
    d = d.round(2)
    d.to_csv(OUT / "detalhe.csv", index=False)
    print(d.groupby(["temporada", "funcao"]).size().to_string())
    for ano in sorted(set(d.temporada), reverse=True):
        x = d[(d.temporada == ano) & (d.funcao == "Zagueiro")].nlargest(8, "indice_det")
        print(ano, "zagueiros:", ", ".join(f"{r.nome} ({r.clube}) {int(r.indice_det)}" for r in x.itertuples()))


if __name__ == "__main__":
    main()
