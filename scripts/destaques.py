"""Melhores por função (geral e por temporada) e jogadores fora da curva, 2016-2026.

Taxas por 90 minutos e porcentagens são "puxadas para a média" (encolhimento bayesiano empírico):
quem jogou pouco fica perto da média da posição até acumular minutos. Isso evita que 2 gols em
100 minutos virem recorde.

Métricas por função (as estatísticas individuais da ESPN são gols, assistências, chutes, faltas, cartões,
defesas e gols sofridos com o jogador em campo):
- Atacante e meio-campo: gols + assistências por 90
- Defensor: gols sofridos pelo time por 90 com ele em campo, relativos ao time sem ele na mesma temporada
- Goleiro: gols evitados = defesas acima do esperado pela % média da liga (temporadas com defesas completas)

Uso: .venv/bin/python scripts/destaques.py  -> relatorios/destaques.md
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]
POS = {"Goalkeeper": "Goleiro", "Defender": "Defensor", "Midfielder": "Meio-campo", "Forward": "Atacante"}
SEM_DEFESAS = {2015, 2020, 2021, 2022}  # a ESPN não tem as defesas completas nesses anos
M0 = 900  # força da média: equivale a 900 minutos (10 jogos) de "média da posição"


def funcao(cod):
    """Código de posição da escalação ESPN -> função."""
    if not isinstance(cod, str) or cod in ("", "SUB"):
        return None
    if cod == "G":
        return "Goleiro"
    if cod in ("D", "SW") or cod.startswith("CD") or cod.endswith("B"):  # zagueiros e laterais (LB, RB, LWB, RWB)
        return "Defensor"
    if cod == "F" or cod.startswith(("CF", "ST", "LF", "RF", "LW", "RW")):
        return "Atacante"
    return "Meio-campo"


def carregar(con):
    pos = pd.read_sql("SELECT jogador_id, posicao FROM escalacoes_espn WHERE titular", con)
    pos["f"] = pos.posicao.map(funcao)
    pos = pos.dropna(subset=["f"]).groupby("jogador_id").f.agg(lambda s: s.value_counts().index[0])
    e = pd.read_sql("""
        SELECT e.partida_id, e.jogador_id, e.clube, e.titular, e.entrou, e.minutos, e.gols, e.assistencias,
               e.chutes, e.chutes_no_alvo, e.faltas_cometidas, e.faltas_sofridas, e.amarelos, e.vermelhos,
               e.defesas, e.gols_sofridos, p.temporada, p.data, j.nome, j.nascimento, j.posicao
        FROM escalacoes_espn e JOIN partidas p USING (partida_id) JOIN jogadores j USING (jogador_id)
        WHERE p.temporada >= 2016 AND e.minutos > 0""", con)
    # posição que ele ocupa quando é titular; senão, a do cadastro da ESPN
    e["posicao"] = e.jogador_id.map(pos).fillna(e.posicao.map(POS))
    e = e.dropna(subset=["posicao"])
    e["idade"] = (pd.to_datetime(e.data) - pd.to_datetime(e.nascimento)).dt.days / 365.25
    return e.fillna({c: 0 for c in ["gols", "assistencias", "chutes", "chutes_no_alvo", "faltas_cometidas",
                                     "faltas_sofridas", "amarelos", "vermelhos", "defesas", "gols_sofridos"]})


def por90_enc(soma, minutos, media90):
    """Taxa por 90 encolhida para a média da posição."""
    return (soma + media90 * M0 / 90) / (minutos + M0) * 90


def agrega(e, chaves):
    return e.groupby(chaves, dropna=False).agg(
        nome=("nome", "first"), posicao=("posicao", "first"), clubes=("clube", lambda s: ", ".join(s.value_counts().index[:2])),
        jogos=("partida_id", "nunique"), minutos=("minutos", "sum"), gols=("gols", "sum"), assist=("assistencias", "sum"),
        chutes=("chutes", "sum"), no_alvo=("chutes_no_alvo", "sum"), gs=("gols_sofridos", "sum"),
        defesas=("defesas", "sum"), amarelos=("amarelos", "sum"), vermelhos=("vermelhos", "sum"),
        faltas=("faltas_cometidas", "sum"), sofridas=("faltas_sofridas", "sum")).reset_index()


def ataque(a, e):
    """G+A/90 encolhido; média por posição."""
    media = e.groupby("posicao").apply(lambda d: (d.gols.sum() + d.assistencias.sum()) / d.minutos.sum() * 90, include_groups=False)
    a["ga90"] = (a.gols + a.assist) / a.minutos * 90
    a["ga90_aj"] = por90_enc(a.gols + a.assist, a.minutos, a.posicao.map(media))
    return a


def defesa(e):
    """Por defensor e temporada: gols sofridos/90 com ele em campo x do time sem ele (mesma temporada)."""
    d = e[e.posicao == "Defensor"]
    time = e.groupby(["clube", "temporada", "partida_id"]).agg(gs_jogo=("gols_sofridos", "max")).reset_index()
    tt = time.groupby(["clube", "temporada"]).agg(gs_total=("gs_jogo", "sum"), jogos=("partida_id", "nunique")).reset_index()
    g = d.groupby(["jogador_id", "clube", "temporada"]).agg(nome=("nome", "first"), minutos=("minutos", "sum"),
                                                            gs=("gols_sofridos", "sum")).reset_index()
    g = g.merge(tt, on=["clube", "temporada"])
    min_sem = g.jogos * 90 - g.minutos
    g["gs90_com"] = g.gs / g.minutos * 90
    g["gs90_sem"] = np.where(min_sem > 270, (g.gs_total - g.gs) / min_sem.clip(lower=1) * 90, np.nan)
    g["dif"] = g.gs90_com - g.gs90_sem  # negativo = time sofre menos com ele
    return g


def goleiros(e):
    """Gols evitados: defesas acima do esperado pela % de defesa média da liga na temporada."""
    g = e[(e.posicao == "Goleiro") & ~e.temporada.isin(SEM_DEFESAS)]
    liga = g.groupby("temporada").apply(lambda d: d.defesas.sum() / (d.defesas.sum() + d.gols_sofridos.sum()), include_groups=False)
    g = g.assign(chutes_gol=g.defesas + g.gols_sofridos, esperado=lambda x: x.chutes_gol * x.temporada.map(liga))
    return g, liga


def fmt(df, cols, dec=None):
    d = df[cols].copy()
    for c, k in (dec or {}).items():
        d[c] = d[c].map(lambda v: "–" if pd.isna(v) else f"{v:+.{k}f}" if c in ("dif", "evitados", "evitados90", "acima") else f"{v:.{k}f}")
    for c in ("minutos", "gols", "assist", "jogos", "no_alvo", "chutes_gol"):
        if c in d:
            d[c] = d[c].astype(int)
    return d.to_markdown(index=False)


def main() -> None:
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    e = carregar(con)
    s = []

    # ---------------- 1. melhores por função, 2016-2026 ----------------
    a = ataque(agrega(e, ["jogador_id"]), e)
    s.append("## 1. Os melhores por função, 2016–2026\n\n`aj.` = taxa puxada para a média da posição (quem jogou pouco fica perto da média). Mínimo de 5.000 minutos.")
    for p in ["Atacante", "Meio-campo"]:
        t = a[(a.posicao == p) & (a.minutos >= 5000)].sort_values("ga90_aj", ascending=False)
        s.append(f"### {p}s: gols + assistências por 90\n\n" + fmt(t.head(10), ["nome", "clubes", "jogos", "minutos", "gols", "assist", "ga90", "ga90_aj"], {"ga90": 2, "ga90_aj": 2}))

    d = defesa(e)
    dj = d.dropna(subset=["gs90_sem"]).groupby("jogador_id").apply(lambda x: pd.Series({
        "nome": x.nome.iloc[0], "clubes": ", ".join(x.clube.value_counts().index[:2]), "minutos": x.minutos.sum(),
        "gs90_com": x.gs.sum() / x.minutos.sum() * 90,
        "dif": np.average(x.dif, weights=x.minutos)}), include_groups=False).reset_index()
    dj["dif_aj"] = dj.dif * dj.minutos / (dj.minutos + 3 * M0)  # encolhimento mais forte: métrica de time, ruidosa
    t = dj[dj.minutos >= 5000].sort_values("dif_aj")
    s.append("### Defensores: gols sofridos pelo time com ele em campo, menos sem ele (mesmas temporadas)\n\n"
             "Negativo = o time sofre menos com ele. É métrica de time: mede contexto (parceiros, goleiro, técnico) tanto quanto o jogador.\n\n"
             + fmt(t.head(10), ["nome", "clubes", "minutos", "gs90_com", "dif", "dif_aj"], {"gs90_com": 2, "dif": 2, "dif_aj": 2}))

    g, liga = goleiros(e)
    gk = g.groupby("jogador_id").agg(nome=("nome", "first"), clubes=("clube", lambda s: ", ".join(s.value_counts().index[:2])),
                                     minutos=("minutos", "sum"), chutes_gol=("chutes_gol", "sum"), defesas=("defesas", "sum"),
                                     esperado=("esperado", "sum")).reset_index()
    gk["evitados"] = gk.defesas - gk.esperado
    gk["evitados90"] = gk.evitados / gk.minutos * 90
    gk["pct_def"] = gk.defesas / gk.chutes_gol * 100
    gk["evitados_aj"] = gk.evitados * gk.chutes_gol / (gk.chutes_gol + 150)
    t = gk[gk.minutos >= 5000].sort_values("evitados_aj", ascending=False)
    s.append(f"### Goleiros: gols evitados (defesas acima do esperado)\n\nSó temporadas com defesas completas na ESPN ({', '.join(str(x) for x in liga.index)}). "
             f"A liga defende {liga.mean():.0%} dos chutes no gol.\n\n"
             + fmt(t.head(8), ["nome", "clubes", "minutos", "chutes_gol", "pct_def", "evitados", "evitados90"], {"pct_def": 1, "evitados": 1, "evitados90": 2})
             + "\n\n**Os que mais sofreram além do esperado:**\n\n"
             + fmt(t.tail(4).iloc[::-1], ["nome", "clubes", "minutos", "chutes_gol", "pct_def", "evitados", "evitados90"], {"pct_def": 1, "evitados": 1, "evitados90": 2}))

    # seleção dos clubes em foco
    for c in FOCO:
        ec = e[e.clube == c]
        ac = ataque(agrega(ec, ["jogador_id"]), e)
        atk = ac[(ac.posicao == "Atacante") & (ac.minutos >= 3000)].nlargest(3, "ga90_aj")
        mei = ac[(ac.posicao == "Meio-campo") & (ac.minutos >= 3000)].nlargest(3, "ga90_aj")
        dc = d[d.clube == c].dropna(subset=["gs90_sem"]).groupby("jogador_id").apply(lambda x: pd.Series({
            "nome": x.nome.iloc[0], "minutos": x.minutos.sum(), "dif": np.average(x.dif, weights=x.minutos)}), include_groups=False).reset_index()
        dc["dif_aj"] = dc.dif * dc.minutos / (dc.minutos + 3 * M0)
        dfs = dc[dc.minutos >= 3000].nsmallest(4, "dif_aj")
        gc = g[g.clube == c].groupby("jogador_id").agg(nome=("nome", "first"), minutos=("minutos", "sum"),
                                                       defesas=("defesas", "sum"), esperado=("esperado", "sum"), chutes_gol=("chutes_gol", "sum"))
        gc["ev"] = (gc.defesas - gc.esperado) * gc.chutes_gol / (gc.chutes_gol + 150)
        gol = gc[gc.minutos >= 3000].nlargest(1, "ev")
        linha = lambda df: ", ".join(df.nome)
        s.append(f"### Seleção 2016–2026 do {c} pelos números (3.000+ minutos pelo clube)\n\n"
                 f"- **Goleiro:** {linha(gol) or '–'}\n- **Defesa:** {linha(dfs)}\n- **Meio:** {linha(mei)}\n- **Ataque:** {linha(atk)}")

    # ---------------- 2. melhores por temporada ----------------
    at = ataque(agrega(e, ["jogador_id", "temporada"]), e)
    linhas = []
    for t in sorted(e.temporada.unique()):
        row = {"temporada": t}
        for p in ["Atacante", "Meio-campo"]:
            x = at[(at.temporada == t) & (at.posicao == p) & (at.minutos >= 1200)].nlargest(1, "ga90_aj")
            row[p] = f"{x.nome.iloc[0]} ({x.clubes.iloc[0].split(',')[0]}, {x.ga90.iloc[0]:.2f})" if len(x) else "–"
        x = d[(d.temporada == t) & (d.minutos >= 1500)].dropna(subset=["gs90_sem"])
        x = x.assign(aj=x.dif * x.minutos / (x.minutos + 3 * M0)).nsmallest(1, "aj")
        row["Defensor"] = f"{x.nome.iloc[0]} ({x.clube.iloc[0]}, {x.dif.iloc[0]:+.2f})" if len(x) else "–"
        if t not in SEM_DEFESAS:
            y = g[g.temporada == t].groupby("jogador_id").agg(nome=("nome", "first"), clube=("clube", "first"), minutos=("minutos", "sum"),
                                                               defesas=("defesas", "sum"), esperado=("esperado", "sum"))
            y = y[y.minutos >= 1500].assign(ev=lambda z: z.defesas - z.esperado).nlargest(1, "ev")
            row["Goleiro"] = f"{y.nome.iloc[0]} ({y.clube.iloc[0]}, {y.ev.iloc[0]:+.1f})" if len(y) else "–"
        else:
            row["Goleiro"] = "sem dados de defesas"
        linhas.append(row)
    s.append("## 2. O melhor de cada função por temporada\n\nAtacante e meio-campo: G+A/90 (mín. 1.200 min). Defensor: gols sofridos/90 com ele − sem ele (mín. 1.500 min). "
             "Goleiro: gols evitados (mín. 1.500 min). 2026 até a rodada atual.\n\n" + pd.DataFrame(linhas).to_markdown(index=False))

    # ---------------- 3. fora da curva ----------------
    s.append("## 3. Fora da curva")
    # finalização
    f = agrega(e[e.posicao.isin(["Atacante", "Meio-campo"])], ["jogador_id"])
    pen = pd.read_sql("""SELECT v.jogador_id, SUM(v.tipo = 'penalty---scored') AS pen_gol, SUM(v.tipo = 'penalty---saved') AS pen_def
                         FROM eventos v JOIN partidas p USING (partida_id) WHERE p.temporada >= 2016 AND v.jogador_id IS NOT NULL
                         GROUP BY v.jogador_id""", con)
    f = f.merge(pen, on="jogador_id", how="left").fillna({"pen_gol": 0, "pen_def": 0})
    f["gols"] = f.gols - f.pen_gol                      # só gols com bola rolando ou falta
    f["no_alvo"] = (f.no_alvo - f.pen_gol - f.pen_def).clip(lower=0)
    conv = f.gols.sum() / f.no_alvo.sum()
    f = f[f.no_alvo >= 60]
    f["conv"] = f.gols / f.no_alvo * 100
    f["acima"] = f.gols - f.no_alvo * conv  # gols acima de uma conversão média
    f["z"] = (f.gols - f.no_alvo * conv) / np.sqrt(f.no_alvo * conv * (1 - conv))
    s.append(f"### Finalização sem pênaltis: gols por chute no alvo (média da liga {conv:.0%}, mín. 60 chutes no alvo)\n\n"
             "`z` mede quantos desvios-padrão a conversão está acima do acaso; acima de 2 é raro por sorte.\n\n"
             + fmt(f.nlargest(8, "z"), ["nome", "clubes", "no_alvo", "gols", "conv", "acima", "z"], {"conv": 0, "acima": 1, "z": 1})
             + "\n\n**Os que mais desperdiçam:**\n\n" + fmt(f.nsmallest(5, "z"), ["nome", "clubes", "no_alvo", "gols", "conv", "acima", "z"], {"conv": 0, "acima": 1, "z": 1}))
    # super-reservas: produção quando entra do banco
    r = e[e.entrou.fillna(0).astype(bool) & ~e.titular.astype(bool)]
    sr = agrega(r, ["jogador_id"])
    sr = sr[sr.minutos >= 600]
    sr["ga90"] = (sr.gols + sr.assist) / sr.minutos * 90
    s.append("### Super-reservas: gols + assistências por 90 vindo do banco (mín. 600 minutos como reserva)\n\n"
             + fmt(sr.nlargest(8, "ga90"), ["nome", "posicao", "clubes", "jogos", "minutos", "gols", "assist", "ga90"], {"ga90": 2}))
    # disciplina
    k = agrega(e, ["jogador_id"])
    k = k[k.minutos >= 5000]
    k["cartoes90"] = (k.amarelos + 2 * k.vermelhos) / k.minutos * 90
    k["jogos_por_cartao"] = k.minutos / 90 / (k.amarelos + 2 * k.vermelhos).clip(lower=1)
    s.append("### Indisciplina: cartões por 90 (vermelho vale 2; mín. 5.000 minutos)\n\n"
             + fmt(k.nlargest(8, "cartoes90"), ["nome", "posicao", "clubes", "minutos", "amarelos", "vermelhos", "cartoes90", "jogos_por_cartao"], {"cartoes90": 2, "jogos_por_cartao": 1})
             + "\n\n**Os mais limpos (defensores e meias):**\n\n"
             + fmt(k[k.posicao.isin(["Defensor", "Meio-campo"])].nsmallest(5, "cartoes90"), ["nome", "posicao", "clubes", "minutos", "amarelos", "vermelhos", "cartoes90", "jogos_por_cartao"], {"cartoes90": 2, "jogos_por_cartao": 1}))
    # temporadas extremas
    at2 = at[(at.minutos >= 1500) & (at.posicao != "Goleiro")].copy()
    st = at2.groupby("posicao").ga90.agg(["mean", "std"])
    at2["z"] = (at2.ga90 - at2.posicao.map(st["mean"])) / at2.posicao.map(st["std"])
    s.append("### Temporadas extremas: G+A/90 numa temporada (mín. 1.500 min), em desvios-padrão da posição\n\n"
             + fmt(at2.nlargest(10, "z"), ["nome", "posicao", "clubes", "temporada", "minutos", "gols", "assist", "ga90", "z"], {"ga90": 2, "z": 1}))
    # idade
    jov = e[e.idade < 20]
    v = agrega(jov, ["jogador_id"])
    v = v[v.minutos >= 1000].assign(ga90=lambda x: (x.gols + x.assist) / x.minutos * 90)
    vel = agrega(e[e.idade >= 34], ["jogador_id"])
    vel = vel[vel.minutos >= 2000].assign(ga90=lambda x: (x.gols + x.assist) / x.minutos * 90)
    s.append("### Precoces: G+A/90 antes dos 20 anos (mín. 1.000 min)\n\n"
             + fmt(v.nlargest(8, "ga90"), ["nome", "posicao", "clubes", "minutos", "gols", "assist", "ga90"], {"ga90": 2})
             + "\n\n### Veteranos: G+A/90 a partir dos 34 anos (mín. 2.000 min)\n\n"
             + fmt(vel.nlargest(8, "ga90"), ["nome", "posicao", "clubes", "minutos", "gols", "assist", "ga90"], {"ga90": 2}))

    # ---------------- 4. habilidade ou sorte? ----------------
    # anos pares x ímpares: se a métrica é habilidade, quem vai bem num lado vai bem no outro
    def repete(df_par, df_impar, col, peso):
        x = df_par.merge(df_impar, on="jogador_id", suffixes=("_p", "_i"))
        x = x[(x[f"{peso}_p"] >= LIM[col]) & (x[f"{peso}_i"] >= LIM[col])]
        return x[f"{col}_p"].corr(x[f"{col}_i"]), len(x)

    LIM = {"conv": 25, "pct": 100, "ga90": 2000, "cart": 2000, "gs90": 2000}
    lado = {}
    for nome, anos in [("par", e.temporada % 2 == 0), ("impar", e.temporada % 2 == 1)]:
        x = e[anos]
        fx = agrega(x[x.posicao.isin(["Atacante", "Meio-campo"])], ["jogador_id"]).merge(pen, on="jogador_id", how="left").fillna(0)
        fx["no_alvo"] = (fx.no_alvo - fx.pen_gol - fx.pen_def).clip(lower=0)
        fx["conv"] = (fx.gols - fx.pen_gol) / fx.no_alvo.replace(0, np.nan)
        gx = x[(x.posicao == "Goleiro") & ~x.temporada.isin(SEM_DEFESAS)].groupby("jogador_id").agg(d=("defesas", "sum"), g=("gols_sofridos", "sum")).reset_index()
        gx["pct"], gx["chutes"] = gx.d / (gx.d + gx.g), gx.d + gx.g
        ax = agrega(x, ["jogador_id"])
        ax["ga90"] = (ax.gols + ax.assist) / ax.minutos * 90
        ax["cart"] = (ax.amarelos + 2 * ax.vermelhos) / ax.minutos * 90
        dx = agrega(x[x.posicao == "Defensor"], ["jogador_id"])
        dx["gs90"] = dx.gs / dx.minutos * 90
        lado[nome] = (fx, gx, ax[ax.posicao.isin(["Atacante", "Meio-campo"])], ax, dx)
    P_, I_ = lado["par"], lado["impar"]
    rep = [("Participação em gols por 90 (atacantes e meias)",) + repete(P_[2], I_[2], "ga90", "minutos"),
           ("Cartões por 90",) + repete(P_[3], I_[3], "cart", "minutos"),
           ("Conversão de chutes no alvo, sem pênaltis",) + repete(P_[0], I_[0], "conv", "no_alvo"),
           ("Gols sofridos por 90 com o defensor em campo",) + repete(P_[4], I_[4], "gs90", "minutos"),
           ("% de defesas do goleiro",) + repete(P_[1], I_[1], "pct", "chutes")]
    tr = pd.DataFrame(rep, columns=["métrica", "correlação anos pares x ímpares", "jogadores"]).round(2)
    s.append("## 4. Habilidade ou sorte?\n\nPara cada métrica, comparo o mesmo jogador nos anos pares e nos ímpares (2016–2026). "
             "Correlação perto de 1 = a métrica mede algo do jogador; perto de 0 = é quase tudo acaso, e os rankings dela devem ser lidos com cuidado.\n\n"
             + tr.to_markdown(index=False)
             + "\n\nLeitura: participação em gols e cartões são traços do jogador. Conversão de finalização e gols sofridos com o defensor "
             "são metade habilidade, metade acaso e contexto (força do time, parceiros), então só desvios muito grandes (|z| ≥ 4) "
             "dizem algo sobre um finalizador. A % de defesas parece estável, mas com poucos goleiros testados por falta de dados.")

    (ROOT / "relatorios" / "destaques.md").write_text(
        "# Destaques e fora da curva, 2016–2026\n\nGerado por `scripts/destaques.py` com escalações e estatísticas individuais da ESPN. "
        "Clubes em foco: Palmeiras, Flamengo e Corinthians.\n\n" + "\n\n".join(s) + "\n")
    print("ok -> relatorios/destaques.md")


if __name__ == "__main__":
    main()
