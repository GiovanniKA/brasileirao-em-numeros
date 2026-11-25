"""Histórias de jogadores da Série A (foco no Palmeiras, depois Flamengo e Corinthians).

1. Índice completo por posição (2016-2026): percentis contra os da mesma posição e na comparação com os companheiros,
   com alertas de bom senso.
2. Pontos gerados: quanto cada gol mudou o resultado (2008+).
3. Duplas garçom-artilheiro (2014+, quando há assistências).
4. Onde nascem os gols: dentro/fora da área, cabeça (coordenadas 2008+).
5. Gols decisivos no fim do jogo (80'+ que mudaram o resultado).
6. Custo-benefício: pontos gerados por milhão de euros pago (Transfermarkt).

Uso: .venv/bin/python scripts/historias.py -> relatorios/historias_jogadores.md (+ gráficos)
"""
import os
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from cores import cor
from destaques import SEM_DEFESAS, funcao
from externos import PESOSFM, fotmob_medidas

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "relatorios" / "img"
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


# Papel tático pelo código de posição da ESPN no jogo (o mais frequente do jogador na temporada).
def papel(cod):
    if not isinstance(cod, str) or cod in ("", "SUB"):
        return None
    if cod == "G":
        return "Goleiro"
    if cod in ("LB", "RB", "LWB", "RWB"):
        return "Lateral"
    if cod in ("D", "SW") or cod.startswith("CD"):
        return "Zagueiro"
    if cod == "M":
        return "Meio"  # código genérico (comum até ~2014): decide pela produção ofensiva, mais abaixo
    if cod == "DM" or cod.startswith("CM"):
        return "Volante"
    if cod.startswith("AM") or cod in ("LM", "RM"):
        return "Meia"
    return "Atacante"


GRUPO = {"Goleiro": "Goleiro", "Zagueiro": "Defensor", "Lateral": "Defensor", "Volante": "Meio-campo", "Meia": "Meio-campo", "Atacante": "Atacante"}
# Peso de cada medida por papel (percentil contra os do mesmo papel no ano). Negativo = quanto menor, melhor.
# Só existem nas fontes abertas: gols, assistências, chutes, faltas, cartões, defesas, gols sofridos em campo e minutos.
PESOS = {
    "Atacante": {"g90": 2, "a90": 1, "alvo90": 1, "conv": 1, "fs90": 0.5, "pg90": 1.5, "part": 1, "impacto": 1},
    "Meia": {"a90": 2, "g90": 1.5, "ch90": 0.5, "fs90": 1, "pg90": 1, "part": 1, "impacto": 1, "cart90": -0.5},
    "Volante": {"ds90": 1.5, "pe90": -0.5, "impacto": 1.5, "defesa_rel": 1.5, "gs90": -1, "uso": 1, "a90": 0.75, "g90": 0.5, "fs90": 0.5, "cart90": -0.75},
    "Lateral": {"ds90": 1, "a90": 1.25, "defesa_rel": 1, "gs90": -1, "impacto": 1, "uso": 0.75, "fs90": 0.5, "g90": 0.25, "cart90": -0.5},
    "Zagueiro": {"ds90": 1, "gs90": -2, "defesa_rel": 1.5, "impacto": 1.5, "uso": 1, "g90": 0.75, "cart90": -0.75, "fc90": -0.25},
    "Goleiro": {"pctdef": 2, "gs90": -1.5, "impacto": 1, "uso": 0.5},
}


FM_JOGOS_MIN = 300  # temporada "completa" no FotMob: pelo menos 300 dos 380 jogos baixados


def moda(x):
    """Valor mais frequente (vazio se não houver)."""
    v = x.dropna().value_counts()
    return v.index[0] if len(v) else ""


def pts(a, b):
    return 3 if a > b else 1 if a == b else 0


def gols_com_contexto(con):
    """Gols da Série A (2008+) em ordem, com o placar antes e o efeito no resultado final, só jogos com eventos completos."""
    g = pd.read_sql("""SELECT v.partida_id, v.tempo, v.minuto, v.acrescimo, v.tipo, v.clube, v.jogador_id, v.jogador2_id, v.x, v.y,
                              p.temporada, p.mandante, p.visitante, p.gols_mandante AS gm, p.gols_visitante AS gv
                       FROM eventos v JOIN partidas p USING (partida_id)
                       WHERE v.gol AND NOT COALESCE(v.penalti_disputa, 0) AND p.temporada >= 2008""", con)
    n = g.groupby("partida_id").size()
    ok = (n == g.groupby("partida_id").apply(lambda d: d.gm.iloc[0] + d.gv.iloc[0], include_groups=False))
    g = g[g.partida_id.isin(ok[ok].index)].sort_values(["partida_id", "tempo", "minuto", "acrescimo"])
    linhas = []
    for pid, d in g.groupby("partida_id"):
        a = b = 0
        for r in d.itertuples():
            casa = r.clube == r.mandante
            antes = (a, b) if casa else (b, a)
            if casa:
                a += 1
            else:
                b += 1
            fim = (r.gm, r.gv) if casa else (r.gv, r.gm)
            linhas.append({**r._asdict(), "casa": casa, "dif_antes": antes[0] - antes[1],
                           "pontos_gerados": pts(*fim) - pts(fim[0] - 1, fim[1])})
    g = pd.DataFrame(linhas)
    g["proprio"] = g.tipo != "own-goal"
    return g


def main():
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))
    nomes = pd.read_sql("SELECT jogador_id, nome FROM jogadores", con).set_index("jogador_id").nome
    s = []
    G = gols_com_contexto(con)
    G["nome"] = G.jogador_id.map(nomes)

    # ---------------- 2. pontos gerados
    pg = G[G.proprio].groupby("jogador_id").agg(nome=("nome", "first"), clube=("clube", moda),
                                                gols=("partida_id", "size"), pontos=("pontos_gerados", "sum"),
                                                periodo=("temporada", lambda x: f"{x.min()}–{x.max()}")).reset_index()
    pg["pontos_por_gol"] = pg.pontos / pg.gols
    top = pg[pg.gols >= 30].nlargest(15, "pontos")
    fig, ax = plt.subplots(figsize=(8, 5.5))
    t = top.iloc[::-1]
    ax.barh(t.nome + " (" + t.clube + ")", t.pontos, color=[cor(c) for c in t.clube])
    for i, (v, g_) in enumerate(zip(t.pontos, t.gols)):
        ax.text(v + 1, i, f"{int(v)} pts em {g_} gols", va="center", fontsize=8)
    ax.set_title("Quem mais gerou pontos com gols, Série A 2008–2026", loc="left", fontsize=11)
    ax.set_xlabel("pontos que os gols renderam ao time"); ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig(IMG / "pontos_gerados.png", dpi=120); plt.close()
    s.append(f"""## 1. Os gols que valem pontos

Cada gol vale o que mudou no resultado: o gol de um 1 a 0 vale 2 pontos (sem ele, empate), o gol de empate num 1 a 1 vale 1,
o quarto gol de um 4 a 0 vale zero. Somando, 2008–2026 (gols contra ficam de fora):

![Pontos gerados](img/pontos_gerados.png)

{top[['nome', 'clube', 'periodo', 'gols', 'pontos', 'pontos_por_gol']].round(2).to_markdown(index=False)}

**Gols mais "valiosos" por gol** (mín. 40 gols): {', '.join(f"{r.nome} ({r.pontos_por_gol:.2f})" for r in pg[pg.gols >= 40].nlargest(5, 'pontos_por_gol').itertuples())}.
**Muitos gols, poucos pontos** (gols em jogos já decididos): {', '.join(f"{r.nome} ({r.pontos_por_gol:.2f})" for r in pg[pg.gols >= 40].nsmallest(4, 'pontos_por_gol').itertuples())}.""")
    for c in FOCO:
        gc = G[G.proprio & (G.clube == c)].groupby("jogador_id").agg(nome=("nome", "first"), gols=("partida_id", "size"),
                                                                     pontos=("pontos_gerados", "sum")).reset_index().nlargest(8, "pontos")
        s.append(f"### {c}: quem mais gerou pontos\n\n" + gc[["nome", "gols", "pontos"]].to_markdown(index=False))

    # ---------------- 5. gols decisivos no fim
    fim = G[G.proprio & (G.minuto >= 80) & (G.pontos_gerados > 0)]
    fc = fim.groupby("clube").agg(gols_decisivos=("partida_id", "size"), pontos=("pontos_gerados", "sum")).reset_index()
    temp = G.groupby("clube").temporada.nunique()
    fc["por_temporada"] = fc.pontos / fc.clube.map(temp)
    fc = fc[fc.clube.map(temp) >= 8].sort_values("por_temporada", ascending=False)
    fj = fim.groupby("jogador_id").agg(nome=("nome", "first"), clube=("clube", moda),
                                       gols=("partida_id", "size"), pontos=("pontos_gerados", "sum")).reset_index().nlargest(10, "pontos")
    s.append(f"""## 2. Decisivos no fim do jogo (gols do 80' em diante que mudaram o resultado)

**Clubes** (8+ temporadas, pontos por temporada vindos desses gols):

{fc.head(8).round(2).to_markdown(index=False)}

Palmeiras: {fc.set_index('clube').por_temporada.get('Palmeiras', float('nan')):.2f} pontos por temporada vindos desses gols, {list(fc.clube).index('Palmeiras') + 1 if 'Palmeiras' in list(fc.clube) else '–'}º entre os {len(fc)} clubes.

**Jogadores:**

{fj[['nome', 'clube', 'gols', 'pontos']].to_markdown(index=False)}""")

    # ---------------- 3. duplas
    d = G[G.proprio & G.jogador2_id.notna() & (G.temporada >= 2014)]
    du = d.groupby(["jogador2_id", "jogador_id"]).agg(gols=("partida_id", "size"), clube=("clube", moda),
                                                      pontos=("pontos_gerados", "sum")).reset_index()
    du["garçom"], du["artilheiro"] = du.jogador2_id.map(nomes), du.jogador_id.map(nomes)
    s.append("## 3. Duplas garçom → artilheiro (2014–2026)\n\n" + du.nlargest(12, "gols")[["garçom", "artilheiro", "clube", "gols", "pontos"]].to_markdown(index=False)
             + "\n\n**Palmeiras:**\n\n" + du[du.clube == "Palmeiras"].nlargest(6, "gols")[["garçom", "artilheiro", "gols", "pontos"]].to_markdown(index=False))

    # ---------------- 4. onde nascem os gols
    # Coordenadas da ESPN em duas escalas: até 2025, x = distância ao gol como fração (pênalti ~0,236);
    # em parte de 2026, x de 0 a 100 rumo ao gol (pênalti ~88,5). Calibradas pelo pênalti (11 m). 2008-2009 vêm zeradas.
    xy = G[G.proprio & G.x.notna() & (G.x > 0) & (G.tipo != "penalty---scored")].copy()
    fr = xy.x <= 1
    xy["dist"] = np.where(fr, xy.x * 11 / 0.236, (100 - xy.x) * 11 / 11.5)
    xy["lat"] = np.where(fr, (xy.y - 0.5) * 68, (xy.y - 50) * 0.68)
    xy["dentro_area"] = (xy.dist <= 16.5) & (xy.lat.abs() <= 20.16)
    # para o mapa: posição em metros num meio-campo (gol em x = 0)
    xy["px"], xy["py"] = xy.dist, xy.lat
    xy["cabeca"] = xy.tipo == "goal---header"
    perfil = xy.groupby("clube").agg(gols=("partida_id", "size"), fora_da_area=("dentro_area", lambda v: 1 - v.mean()),
                                     cabeca=("cabeca", "mean")).reset_index()
    perfil = perfil[perfil.gols >= 300]
    liga = xy.dentro_area.mean(), xy.cabeca.mean()
    pj = xy.groupby("jogador_id").agg(nome=("nome", "first"), clube=("clube", moda),
                                      gols=("partida_id", "size"), fora=("dentro_area", lambda v: int((~v).sum()))).reset_index()
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    ax.add_patch(plt.Rectangle((-34, 0), 68, 40, fill=False, color="#999"))          # campo até 40 m do gol
    ax.add_patch(plt.Rectangle((-20.16, 0), 40.32, 16.5, fill=False, color="#999"))  # grande área
    ax.add_patch(plt.Rectangle((-9.16, 0), 18.32, 5.5, fill=False, color="#999"))    # pequena área
    ax.plot([-3.66, 3.66], [0, 0], color="#333", lw=3)                               # gol
    o = xy[xy.clube != "Palmeiras"].sample(min(4000, (xy.clube != "Palmeiras").sum()), random_state=0)
    ax.scatter(o.py, o.px, s=4, color="#cfcfcf", label="outros clubes (amostra)")
    pal = xy[xy.clube == "Palmeiras"]
    ax.scatter(pal.py, pal.px, s=9, color=cor("Palmeiras"), label=f"Palmeiras ({len(pal)} gols)")
    ax.set_xlim(-35, 35); ax.set_ylim(-2, 41); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("De onde saem os gols do Palmeiras, 2010–2026 (sem pênaltis)", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    plt.tight_layout(); plt.savefig(IMG / "mapa_gols_palmeiras.png", dpi=120); plt.close()
    s.append(f"""## 4. Onde nascem os gols (2010–2026, sem pênaltis)

Na liga, {1 - liga[0]:.0%} dos gols saem de fora da área e {liga[1]:.0%} são de cabeça. Distância média do gol: {xy.dist.mean():.1f} m.

![Mapa](img/mapa_gols_palmeiras.png)

**Clubes que mais marcam de fora da área:** {', '.join(f"{r.clube} ({r.fora_da_area:.0%})" for r in perfil.nlargest(5, 'fora_da_area').itertuples())}.
**Clubes que mais marcam de cabeça:** {', '.join(f"{r.clube} ({r.cabeca:.0%})" for r in perfil.nlargest(5, 'cabeca').itertuples())}.
**Palmeiras, Flamengo e Corinthians:** {'; '.join(f"{r.clube}: {r.fora_da_area:.0%} de fora, {r.cabeca:.0%} de cabeça" for r in perfil[perfil.clube.isin(FOCO)].itertuples())}.

**Mais gols de fora da área:**

{pj.nlargest(8, 'fora')[['nome', 'clube', 'gols', 'fora']].rename(columns={'fora': 'de fora da área'}).to_markdown(index=False)}""")

    # ---------------- 1. índice por posição
    e = pd.read_sql("""SELECT e.jogador_id, e.clube, e.partida_id, e.minutos, e.titular, e.posicao AS cod, e.gols, e.assistencias,
                              e.chutes, e.chutes_no_alvo, e.faltas_cometidas, e.faltas_sofridas, e.amarelos, e.vermelhos,
                              e.defesas, e.gols_sofridos, p.temporada
                       FROM escalacoes_espn e JOIN partidas p USING (partida_id) WHERE p.temporada >= 2008 AND e.minutos > 0""", con)
    e = e.fillna({c: 0 for c in e.columns if c not in ("cod", "clube")})
    pos = e[e.titular.astype(bool)].assign(f=lambda x: x.cod.map(papel)).dropna(subset=["f"]).groupby(["jogador_id", "temporada"]).f.agg(moda)
    e = e.join(pos.rename("funcao"), on=["jogador_id", "temporada"])
    # pontos do time em cada jogo, para o impacto com e sem o jogador
    jc = pd.read_sql("SELECT partida_id, clube, gols_pro, gols_contra FROM jogos_clube", con)
    jc["pts_time"] = np.where(jc.gols_pro > jc.gols_contra, 3, np.where(jc.gols_pro == jc.gols_contra, 1, 0))
    e = e.merge(jc[["partida_id", "clube", "pts_time"]], on=["partida_id", "clube"], how="left")
    e["jogou45"] = e.minutos >= 45
    e["pts45"] = e.pts_time.where(e.jogou45, 0)
    gt = e.groupby(["partida_id", "clube"]).gols.sum().rename("gols_time")  # gols do time (pelos jogadores) por jogo
    e = e.join(gt, on=["partida_id", "clube"])
    pgs = G[G.proprio].groupby(["jogador_id", "temporada"]).pontos_gerados.sum()
    pen = G[G.tipo == "penalty---scored"].groupby(["jogador_id", "temporada"]).size()
    a = e.groupby(["jogador_id", "temporada"]).agg(funcao=("funcao", "first"),
                                                  clube=("clube", moda), min=("minutos", "sum"),
                                                  g=("gols", "sum"), a=("assistencias", "sum"), ch=("chutes", "sum"), alvo=("chutes_no_alvo", "sum"),
                                                  fc=("faltas_cometidas", "sum"), fs=("faltas_sofridas", "sum"),
                                                  cart=("amarelos", "sum"), verm=("vermelhos", "sum"), dfs=("defesas", "sum"),
                                                  gs=("gols_sofridos", "sum"), gols_time=("gols_time", "sum"),
                                                  pts_com=("pts45", "sum"),
                                                  j_com=("jogou45", "sum")).reset_index()
    a = a[(a["min"] >= 900) & a.funcao.notna()]
    a["nome"] = a.jogador_id.map(nomes)
    gen = a.funcao == "Meio"
    a.loc[gen, "funcao"] = np.where((a.g + a.a)[gen] / (a["min"][gen] / 90) >= 0.25, "Meia", "Volante")
    # FotMob: onde ele jogou de fato. O código da ESPN confunde volante e meia; com 5+ jogos de titular no FotMob,
    # quem fica na linha do meio (sem muita produção ofensiva) é volante e quem joga mais à frente é meia.
    fm = fotmob_medidas(con)
    pos_arq = ROOT / "data" / "processed" / "fotmob_posicoes.csv"
    if len(fm) and pos_arq.exists():
        ps = pd.read_csv(pos_arq).dropna(subset=["x"])
        ps = ps[ps.posicao_id != 11]  # goleiro
        ps["meio"] = (ps.x >= 0.38) & (ps.x < 0.6)
        ps["frente"] = ps.x >= 0.6
        lin = ps.groupby(["temporada", "jogador_fm"]).agg(n=("x", "size"), meio=("meio", "mean"), frente=("frente", "mean")).reset_index()
        lin = lin.merge(fm[["temporada", "jogador_fm", "jogador_id"]].drop_duplicates(), on=["temporada", "jogador_fm"])
        lin = lin[lin.n >= 5].groupby(["jogador_id", "temporada"])[["meio", "frente"]].mean()
        k = list(zip(a.jogador_id, a.temporada))
        meio = pd.Series([lin.meio.get(x) for x in k], index=a.index)
        frente = pd.Series([lin.frente.get(x) for x in k], index=a.index)
        ofens = (a.g + a.a) / (a["min"] / 90)
        vira_vol = (a.funcao == "Meia") & (meio >= 0.6) & (ofens < 0.25)
        vira_meia = (a.funcao == "Volante") & (frente >= 0.6)
        a.loc[vira_vol, "funcao"] = "Volante"
        a.loc[vira_meia, "funcao"] = "Meia"
        print(f"papel pelo FotMob: {vira_vol.sum()} meias viraram volantes, {vira_meia.sum()} volantes viraram meias")
    a["pg"] = [pgs.get((j, t), 0) for j, t in zip(a.jogador_id, a.temporada)]
    a["pen"] = [pen.get((j, t), 0) for j, t in zip(a.jogador_id, a.temporada)]
    m90 = a["min"] / 90
    a = a.assign(g90=a.g / m90, a90=a.a / m90, alvo90=a.alvo / m90, ch90=a.ch / m90, fs90=a.fs / m90, fc90=a.fc / m90,
                 cart90=(a.cart + 2 * a.verm) / m90, pg90=a.pg / m90, gs90=a.gs / m90,
                 part=(a.g + a.a) / a.gols_time.replace(0, np.nan), conv=(a.g - a.pen + 2) / (a.alvo - a.pen + 7),
                 pctdef=(a.dfs + 15) / (a.dfs + a.gs + 21))
    # time sem ele (defensores): gols sofridos por 90 do time na temporada sem o jogador
    tt = e.groupby(["clube", "temporada", "partida_id"]).gols_sofridos.max().groupby(["clube", "temporada"]).agg(["sum", "size"])
    a["gs90_sem"] = [(tt.loc[(c, t), "sum"] - gs) / max(1, tt.loc[(c, t), "size"] * 90 - mi) * 90 if (c, t) in tt.index else np.nan
                     for c, t, gs, mi in zip(a.clube, a.temporada, a.gs, a["min"])]
    peso = a["min"] / (a["min"] + 1500)  # puxa para zero quem jogou pouco (o "sem ele" fica com amostra pequena)
    a["defesa_rel"] = (a.gs90_sem - a.gs90) * peso  # positivo = time sofre menos com ele
    # impacto em pontos: pontos por jogo do time com ele (45+ min) menos sem ele, também puxado para zero
    tp = jc.merge(e[["partida_id", "clube"]].drop_duplicates(), on=["partida_id", "clube"]) \
        .merge(pd.read_sql("SELECT partida_id, temporada FROM partidas", con), on="partida_id").groupby(["clube", "temporada"]).agg(pts=("pts_time", "sum"), j=("pts_time", "size"))
    a["ppj_com"] = a.pts_com / a.j_com.replace(0, np.nan)
    # puxado para zero pelos dois lados: poucos jogos com ele OU poucos jogos sem ele (titular absoluto) = pouca informação
    a["impacto"] = [(pc / jc_ - (tp.loc[(c, t), "pts"] - pc) / max(1, tp.loc[(c, t), "j"] - jc_)) * jc_ / (jc_ + 15) * (tp.loc[(c, t), "j"] - jc_) / (tp.loc[(c, t), "j"] - jc_ + 8)
                    if (c, t) in tp.index and jc_ > 0 else np.nan for c, t, pc, jc_ in zip(a.clube, a.temporada, a.pts_com, a.j_com)]
    a["uso"] = [mi / (90 * tp.loc[(c, t), "j"]) if (c, t) in tp.index else np.nan for c, t, mi in zip(a.clube, a.temporada, a["min"])]
    a["grupo"] = a.funcao.map(GRUPO)
    # desarmes e passes errados do Cartola FC (scripts/cartola.py; 2014-2026 sem 2021; passe errado só até 2019)
    cf = ROOT / "data" / "processed" / "cartola_temporada.csv"
    if cf.exists():
        ca = pd.read_csv(cf)[["jogador_id", "temporada", "DS", "PE"]]
        a = a.merge(ca, on=["jogador_id", "temporada"], how="left")
        a["ds90"] = a.DS / (a["min"] / 90)
        a["pe90"] = np.where(a.temporada <= 2019, a.PE / (a["min"] / 90), np.nan)
    else:
        a["ds90"] = a["pe90"] = np.nan
    # FotMob (passes, duelos, desarmes, xG, nota por jogo): nas temporadas que ele cobre inteiras, metade do peso vai
    # para essas medidas técnicas e metade para as de resultado e contexto acima (os desarmes do Cartola saem, o FotMob já mede)
    FM_COMPLETA = set(fm.loc[fm.jogos_liga >= FM_JOGOS_MIN, "temporada"]) if len(fm) else set()
    if len(fm):
        cols = sorted({k for v in PESOSFM.values() for k in v})
        w = fm.minutos.clip(lower=1)
        fmx = fm[["jogador_id", "temporada"]].assign(**{"fm_" + k: fm[k] * w for k in cols}, _w=w).groupby(["jogador_id", "temporada"]).sum()
        fmx = fmx[[c for c in fmx if c.startswith("fm_")]].div(fmx._w, axis=0).reset_index()  # média ponderada por minutos (troca de clube no ano)
        a = a.merge(fmx, on=["jogador_id", "temporada"], how="left")

    def pesos_fm(f):
        base = {k: w for k, w in PESOS[f].items() if k not in ("ds90", "pe90")}
        tec = {"fm_" + k: w for k, w in PESOSFM[f].items()}
        sb, st = sum(map(abs, base.values())), sum(map(abs, tec.values()))
        return {**{k: w * st / sb for k, w in base.items()}, **tec}

    a["indice"] = np.nan
    for f, mt in PESOS.items():
        for t in a.temporada.unique():
            sel = (a.funcao == f) & (a.temporada == t)
            mt2 = pesos_fm(f) if t in FM_COMPLETA else mt
            if f == "Goleiro" and t in SEM_DEFESAS:
                mt2 = {k: w for k, w in mt2.items() if k != "pctdef"}
            pc = sum(w * a.loc[sel, k].rank(pct=True).fillna(0.5) if w > 0 else -w * (1 - a.loc[sel, k].rank(pct=True).fillna(0.5)) for k, w in mt2.items())  # sem a medida: neutro
            a.loc[sel, "indice"] = 100 * pc / sum(abs(w) for w in mt2.values())
    # percentis de cada medida contra os do mesmo papel no ano (para o comparador do painel); maior = melhor
    for k in ["g90", "a90", "alvo90", "fs90", "pg90", "part", "impacto", "defesa_rel", "uso", "gs90", "cart90", "pctdef", "ds90"]:
        r = a.groupby(["funcao", "temporada"])[k].rank(pct=True)
        a["p_" + k] = (100 * ((1 - r) if k in ("gs90", "cart90") else r)).round()
    def alertas(r):
        al = []
        if r.g >= 5 and r.pen / max(r.g, 1) >= 0.35:
            al.append("muitos gols de pênalti")
        if r.part >= 0.45:
            al.append("o time joga para ele")
        if r["min"] < 1500:
            al.append("amostra pequena")
        return ", ".join(al)
    a["alertas"] = a.apply(alertas, axis=1)
    carreira = a.groupby("jogador_id").apply(lambda d: pd.Series({
        "nome": d.nome.iloc[0], "funcao": d.funcao.iloc[0], "clubes": ", ".join(d.clube.value_counts().index[:2]),
        "temporadas": len(d), "indice_medio": np.average(d.indice, weights=d["min"]), "melhor_temporada": int(d.loc[d.indice.idxmax(), "temporada"])}),
        include_groups=False).reset_index()
    partes = []
    for f, plural in [("Atacante", "Atacantes"), ("Meia", "Meias"), ("Volante", "Volantes"), ("Lateral", "Laterais"), ("Zagueiro", "Zagueiros"), ("Goleiro", "Goleiros")]:
        c = carreira[(carreira.funcao == f) & (carreira.temporadas >= 4)].nlargest(8, "indice_medio")
        partes.append(f"**{plural}** (4+ temporadas com 900+ minutos):\n\n" + c[["nome", "clubes", "temporadas", "indice_medio", "melhor_temporada"]].round(0).to_markdown(index=False))
    pal = a[a.clube == "Palmeiras"].sort_values(["temporada", "indice"], ascending=[True, False])
    melhor_ano = pal.groupby(["temporada", "funcao"]).head(1).pivot(index="temporada", columns="funcao", values="nome").reindex(columns=["Goleiro", "Zagueiro", "Lateral", "Volante", "Meia", "Atacante"])
    al = a[a.alertas.str.contains("joga para ele|pênalti") & (a.indice >= 70)].nlargest(8, "indice")
    s.insert(0, f"""## 0. Índice completo por posição (2016–2026)

Cada jogador, em cada temporada (900+ minutos), recebe um índice de 0 a 100: a média ponderada dos seus percentis contra os
do mesmo papel naquele ano. O papel vem do código de posição da ESPN em cada jogo (o mais frequente): zagueiro, lateral,
volante, meia, atacante ou goleiro. Os pesos de cada papel estão em `PESOS` no script. Medidas novas: impacto (pontos por
jogo do time com ele em campo 45+ min, menos sem ele, puxado para zero com poucos jogos), defesa relativa (gols sofridos
por 90 com e sem ele) e uso (fração dos minutos do time). Desde 2014, desarmes do Cartola FC. Nas temporadas que o FotMob cobre inteiras
(hoje: {", ".join(map(str, sorted(FM_COMPLETA))) or "nenhuma"}), metade do peso vai para passes, duelos, desarmes, xG e nota do FotMob
(`PESOSFM` em externos.py) e metade para as medidas acima.

""" + "\n\n".join(partes) + f"""

**Palmeiras, o melhor de cada posição por temporada (pelo índice):**

{melhor_ano.to_markdown()}

**Bom senso: números altos com alerta** (o índice alto pode enganar):

{al[['nome', 'clube', 'temporada', 'funcao', 'indice', 'alertas']].round(0).to_markdown(index=False)}""")

    # ---------------- 6. custo-benefício
    tr = pd.read_sql("""SELECT t.jogador_id, t.para_clube, t.data, t.valor_eur, m.para_clube AS clube_br, m.primeiro_jogo_para
                        FROM movimentacoes m JOIN transferencias t ON t.jogador_id = m.jogador_id AND t.data = m.data_transferencia_tm
                        WHERE t.valor_eur > 0""", con)
    if len(tr):
        pgc = G[G.proprio].groupby(["jogador_id", "clube"]).pontos_gerados.sum()
        tr["pontos"] = [pgc.get((j, c), 0) for j, c in zip(tr.jogador_id, tr.clube_br)]
        tr["nome"] = tr.jogador_id.map(nomes)
        tr["mi_eur"] = tr.valor_eur / 1e6
        tr["pontos_por_milhao"] = tr.pontos / tr.mi_eur
        tr = tr[tr.mi_eur >= 1]
        s.append("## 5. Custo-benefício (contratações entre clubes da Série A com valor no Transfermarkt)\n\n"
                 "Pontos gerados pelos gols do jogador no clube novo, por milhão de euros pago.\n\n"
                 + tr.nlargest(10, "pontos_por_milhao")[["nome", "clube_br", "data", "mi_eur", "pontos", "pontos_por_milhao"]].round(1).to_markdown(index=False)
                 + "\n\n**Palmeiras:**\n\n" + tr[tr.clube_br == "Palmeiras"].sort_values("pontos_por_milhao", ascending=False)[["nome", "data", "mi_eur", "pontos", "pontos_por_milhao"]].round(1).to_markdown(index=False))

    a[["jogador_id", "nome", "temporada", "clube", "funcao", "grupo", "min", "indice", "g", "a", "pg", "part", "impacto", "defesa_rel", "uso", "gs90", "ds90", "alertas"] + [c for c in a.columns if c.startswith("p_")]].round(3).to_sql("indice_jogador", con, if_exists="replace", index=False)
    (ROOT / "relatorios" / "historias_jogadores.md").write_text(
        "# Histórias dos jogadores da Série A\n\nGerado por `scripts/historias.py` (eventos lance a lance e escalações da ESPN, transferências do Transfermarkt). "
        "Foco no Palmeiras, depois Flamengo e Corinthians. Gráficos nas cores dos clubes.\n\n" + "\n\n".join(s) + "\n")
    print("\n\n".join(s)[:6000])


if __name__ == "__main__":
    main()
