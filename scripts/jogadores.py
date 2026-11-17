"""Análises de jogadores (2016-2026), com destaque para Palmeiras, Flamengo e Corinthians.

1. Participação em gols por 90 min (gols + assistências), mínimo de minutos
2. Contratações dos clubes em foco: rendimento antes x depois e valor pago (Transfermarkt)
3. Curva de idade por posição (minutos e produção)
4. Impacto em campo: pontos acima do esperado pelo Elo com o jogador titular x sem ele

Uso: .venv/bin/python scripts/jogadores.py   -> relatorios/jogadores.md (+ gráficos), data/processed/jogadores_painel.json
"""
import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "relatorios"
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]
CORES = {"Palmeiras": "#1b7f3b", "Flamengo": "#c8102e", "Corinthians": "#2d2d2d"}
DESDE = 2016  # assistências da ESPN faltam em 2015
POS = {"Goalkeeper": "Goleiro", "Defender": "Defensor", "Midfielder": "Meio-campo", "Forward": "Atacante"}


def carregar(con) -> pd.DataFrame:
    e = pd.read_sql(f"""
        SELECT e.partida_id, e.jogador_id, e.clube, e.titular, e.minutos, e.gols, e.assistencias, e.chutes,
               e.chutes_no_alvo, e.amarelos, e.vermelhos, p.temporada, p.data, p.mandante, p.visitante,
               p.gols_mandante, p.gols_visitante, j.nome, j.nascimento, j.posicao
        FROM escalacoes_espn e JOIN partidas p USING (partida_id) JOIN jogadores j USING (jogador_id)
        WHERE p.temporada >= {DESDE} AND e.minutos > 0""", con)
    e["idade"] = (pd.to_datetime(e.data) - pd.to_datetime(e.nascimento)).dt.days / 365.25
    e["posicao"] = e.posicao.map(POS)
    return e


def por90(df, minimo):
    g = df.groupby(["jogador_id", "nome", "posicao"], dropna=False).agg(
        clubes=("clube", lambda s: ", ".join(s.value_counts().index[:2])), jogos=("partida_id", "nunique"),
        minutos=("minutos", "sum"), gols=("gols", "sum"), assist=("assistencias", "sum")).reset_index()
    g = g[g.minutos >= minimo]
    g["ga90"] = (g.gols + g.assist) / g.minutos * 90
    g["g90"] = g.gols / g.minutos * 90
    return g.sort_values("ga90", ascending=False)


def impacto(con, e, clube, min_tit=20, min_sem=8):
    """Pontos acima do esperado (Elo) por jogo do clube, com o jogador titular x sem ele, nas temporadas em que
    ele esteve no clube. Descritivo: não separa o efeito do jogador do contexto (lesões, rodízio, técnico)."""
    el = pd.read_sql(f"""SELECT l.partida_id, l.p_casa, l.p_empate, l.p_fora, p.mandante, p.gols_mandante gm, p.gols_visitante gv
                         FROM elo l JOIN partidas p USING (partida_id) WHERE l.temporada >= {DESDE}
                           AND (p.mandante = '{clube}' OR p.visitante = '{clube}')""", con)
    casa = el.mandante == clube
    esp = np.where(casa, 3 * el.p_casa + el.p_empate, 3 * el.p_fora + el.p_empate)
    real = np.where(casa, np.select([el.gm > el.gv, el.gm == el.gv], [3, 1], 0), np.select([el.gv > el.gm, el.gm == el.gv], [3, 1], 0))
    el["pae"] = real - esp  # pontos acima do esperado
    c = e[e.clube == clube]
    tit = c[c.titular.astype(bool)].groupby("jogador_id").partida_id.apply(set)
    temp = c.groupby("jogador_id").temporada.apply(set)
    jogo_temp = pd.read_sql(f"SELECT partida_id, temporada FROM partidas WHERE temporada >= {DESDE}", con).set_index("partida_id").temporada
    el["temporada"] = el.partida_id.map(jogo_temp)
    linhas = []
    for jid, jogos in tit.items():
        base = el[el.temporada.isin(temp[jid])]
        com, sem = base[base.partida_id.isin(jogos)], base[~base.partida_id.isin(jogos)]
        if len(com) >= min_tit and len(sem) >= min_sem:
            se = np.sqrt(com.pae.var() / len(com) + sem.pae.var() / len(sem))
            linhas.append({"jogador_id": jid, "titular_em": len(com), "sem_ele": len(sem),
                           "pae_com": com.pae.mean(), "pae_sem": sem.pae.mean(), "margem": 2 * se})
    r = pd.DataFrame(linhas)
    r["impacto"] = r.pae_com - r.pae_sem
    r["sinal"] = np.where(r.impacto.abs() > r.margem, "acima do ruído", "≈ ruído")
    nomes = e.drop_duplicates("jogador_id").set_index("jogador_id")[["nome", "posicao"]]
    return r.join(nomes, on="jogador_id").sort_values("impacto", ascending=False)


def contratacoes(con, e, clube):
    """Chegadas ao clube (movimentacoes): G+A/90 e fatia de minutos no clube anterior x no novo."""
    m = pd.read_sql(f"""SELECT m.*, j.nome, j.posicao FROM movimentacoes m JOIN jogadores j USING (jogador_id)
                        WHERE m.para_clube = '{clube}' AND m.primeiro_jogo_para >= '{DESDE}-01-01'""", con)
    m["posicao"] = m.posicao.map(POS)
    tot = e.groupby(["clube", "temporada"]).partida_id.nunique() * 90
    linhas = []
    for _, r in m.iterrows():
        x = e[e.jogador_id == r.jogador_id]
        antes = x[(x.clube == r.de_clube) & (x.data <= r.ultimo_jogo_de)]
        depois = x[(x.clube == clube) & (x.data >= r.primeiro_jogo_para)]
        if antes.minutos.sum() < 900 or depois.minutos.sum() < 900:
            continue
        f = lambda d: (d.gols.sum() + d.assistencias.sum()) / d.minutos.sum() * 90
        uso = lambda d, c: d.minutos.sum() / sum(tot.get((c, t), np.nan) for t in d.temporada.unique())
        linhas.append({"nome": r.nome, "posicao": r.posicao, "de": r.de_clube, "chegada": r.primeiro_jogo_para[:7],
                       "valor_mi_eur": (r.valor_eur_tm or np.nan) / 1e6 if pd.notna(r.valor_eur_tm) else np.nan,
                       "ga90_antes": f(antes), "ga90_depois": f(depois),
                       "uso_antes": uso(antes, r.de_clube), "uso_depois": uso(depois, clube), "jogos_depois": len(depois)})
    return pd.DataFrame(linhas)


def main() -> None:
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    e = carregar(con)
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    s, painel = [], {}

    # 1. participação em gols
    geral = por90(e, 5000)
    s.append("## 1. Participação em gols por 90 minutos (2016–2026, mínimo 5.000 minutos)\n\n"
             + fmt(geral.head(15), ["nome", "posicao", "clubes", "jogos", "minutos", "gols", "assist", "ga90"]))
    painel["artilharia_por90"] = geral.head(25)[["nome", "posicao", "clubes", "jogos", "minutos", "gols", "assist", "ga90"]].round(3).to_dict("records")
    for c in FOCO:
        t = por90(e[e.clube == c], 2000)
        s.append(f"### {c} (mínimo 2.000 minutos pelo clube)\n\n" + fmt(t.head(10), ["nome", "posicao", "jogos", "minutos", "gols", "assist", "ga90"]))
        painel.setdefault("clubes", {})[c] = {"por90": t.head(15)[["nome", "posicao", "jogos", "minutos", "gols", "assist", "ga90"]].round(3).to_dict("records")}

    # 2026 por clube em foco
    for c in FOCO:
        t = por90(e[(e.clube == c) & (e.temporada == 2026)], 0).sort_values("minutos", ascending=False)
        painel["clubes"][c]["elenco_2026"] = t.head(22)[["nome", "posicao", "jogos", "minutos", "gols", "assist"]].to_dict("records")

    # 2. contratações
    s.append("## 2. Contratações (chegadas desde 2016, com 900+ minutos antes e depois)\n\n"
             "`uso` = fatia dos minutos do clube que o jogador jogou; `G+A/90` = gols + assistências por 90 minutos. "
             "Valor da transferência do Transfermarkt quando há.")
    for c in FOCO:
        t = contratacoes(con, e, c)
        t["delta"] = t.ga90_depois - t.ga90_antes
        ataque = t[t.posicao.isin(["Atacante", "Meio-campo"])].sort_values("delta", ascending=False)
        s.append(f"### {c}: {len(t)} contratações analisadas\n\n**Mais cresceram em G+A/90 (atacantes e meias):**\n\n"
                 + fmt(ataque.head(6), ["nome", "posicao", "de", "chegada", "valor_mi_eur", "ga90_antes", "ga90_depois", "uso_depois"])
                 + "\n\n**Mais caíram:**\n\n"
                 + fmt(ataque.tail(4).iloc[::-1], ["nome", "posicao", "de", "chegada", "valor_mi_eur", "ga90_antes", "ga90_depois", "uso_depois"])
                 + f"\n\nMediana: G+A/90 {t.ga90_antes.median():.2f} → {t.ga90_depois.median():.2f}; uso {t.uso_antes.median():.0%} → {t.uso_depois.median():.0%}.")
        painel["clubes"][c]["contratacoes"] = t.sort_values("chegada").round(3).replace({np.nan: None}).to_dict("records")

    # 3. curva de idade
    e["faixa"] = e.idade.round()
    curva = e[e.faixa.between(17, 40)].dropna(subset=["posicao", "idade"]).groupby(["posicao", "faixa"]).minutos.sum().unstack(0)
    curva = curva / curva.sum()  # distribuição dos minutos por idade dentro de cada posição
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for p, cor in zip(["Goleiro", "Defensor", "Meio-campo", "Atacante"], ["#805ad5", "#2b6cb0", "#2f855a", "#c53030"]):
        ax.plot(curva.index, 100 * curva[p], label=p, color=cor, lw=2)
    ax.set_xlabel("idade"); ax.set_ylabel("% dos minutos da posição")
    ax.set_title("Em que idade cada posição joga na Série A (2016–2026)", loc="left")
    ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout(); plt.savefig(OUT / "img" / "idade_minutos.png", dpi=120); plt.close()
    pico = {p: int(curva[p].idxmax()) for p in curva}
    med = e.dropna(subset=["posicao", "idade"]).groupby("posicao").apply(lambda d: np.average(d.idade, weights=d.minutos), include_groups=False)
    atk = e[e.posicao == "Atacante"].groupby("faixa").agg(m=("minutos", "sum"), g=("gols", "sum"))
    atk = atk[(atk.m > 20000) & (atk.index <= 36)]
    g90 = (atk.g / atk.m * 90)
    idade_clube = e[e.clube.isin(FOCO) & (e.temporada == 2026)].groupby("clube").apply(
        lambda d: np.average(d.idade.dropna(), weights=d.minutos[d.idade.notna()]), include_groups=False)
    s.append(f"""## 3. Curva de idade

![Idade](img/idade_minutos.png)

Idade com mais minutos: {", ".join(f"{p} {a}" for p, a in pico.items())}. Idade média ponderada por minutos: {", ".join(f"{p} {v:.1f}" for p, v in med.items())}.
Atacantes marcam mais por 90 minutos aos {int(g90.idxmax())} anos ({g90.max():.2f} gols/90; faixas de 18 a 36 anos com 20 mil+ minutos). Acima disso a taxa sobe de novo por viés de sobrevivência: só os melhores continuam jogando.

Idade média (ponderada por minutos) em 2026: {", ".join(f"{c} {v:.1f}" for c, v in idade_clube.items())}.""")
    painel["idade"] = {"curva": {p: {int(k): round(float(v), 4) for k, v in curva[p].items()} for p in curva},
                       "media_2026": {c: round(float(v), 1) for c, v in idade_clube.items()}}

    # 4. impacto em campo
    s.append("## 4. Impacto em campo: pontos acima do esperado pelo Elo, titular x fora do time\n\n"
             "Compara os jogos do clube, nas temporadas em que o jogador estava lá, com ele titular e sem ele. "
             "`pae` = pontos acima do esperado pelo Elo, por jogo (desconta a força do adversário e o mando). "
             "É descritivo: não isola o jogador de lesões, rodízio, troca de técnico ou fase do time. "
             "`margem` = ±2 erros-padrão: diferenças menores que ela são compatíveis com acaso.")
    for c in FOCO:
        t = impacto(con, e, c)
        s.append(f"### {c}\n\n**Maior impacto:**\n\n" + fmt(t.head(8), ["nome", "posicao", "titular_em", "sem_ele", "pae_com", "pae_sem", "impacto", "margem", "sinal"])
                 + "\n\n**Menor impacto:**\n\n" + fmt(t.tail(4).iloc[::-1], ["nome", "posicao", "titular_em", "sem_ele", "pae_com", "pae_sem", "impacto", "margem", "sinal"])
                 + f"\n\n{(t.sinal == 'acima do ruído').sum()} de {len(t)} jogadores ficam acima da margem de erro (±2 erros-padrão); "
                 f"por acaso, esperaríamos ~{0.05 * len(t):.0f}.")
        painel["clubes"][c]["impacto"] = t.round(3).to_dict("records")
        acima = painel.setdefault("_acima", [0, 0])
        acima[0] += int((t.sinal == "acima do ruído").sum()); acima[1] += len(t)
    a, n = painel.pop("_acima")
    s.append(f"**Conclusão:** nos três clubes, {a} de {n} jogadores passam da margem de erro, e o acaso sozinho produziria ~{0.05 * n:.0f}. "
             "Com 20 a 150 jogos por jogador, titular x fora não separa jogadores com confiança; trate a tabela como curiosidade, "
             "não como ranking. Para medir contribuição individual seriam precisos mais jogos ou dados de lance (xG, passes por jogador).")

    (OUT / "jogadores.md").write_text("# Jogadores do Brasileirão, 2016–2026\n\nGerado por `scripts/jogadores.py` "
                                      "(escalações e estatísticas da ESPN, transferências do Transfermarkt). Foco: Palmeiras, Flamengo e Corinthians.\n\n"
                                      + "\n\n".join(s) + "\n")
    (ROOT / "data" / "processed" / "jogadores_painel.json").write_text(json.dumps(painel, ensure_ascii=False, default=float))
    print("ok -> relatorios/jogadores.md")


def fmt(df, cols):
    d = df[cols].copy()
    for c in d.columns:
        if c in ("ga90", "ga90_antes", "ga90_depois", "g90", "pae_com", "pae_sem", "impacto", "margem"):
            d[c] = d[c].map(lambda v: f"±{v:.2f}" if c == "margem" else f"{v:+.2f}" if c in ("pae_com", "pae_sem", "impacto") else f"{v:.2f}")
        elif c in ("uso_antes", "uso_depois"):
            d[c] = d[c].map(lambda v: f"{v:.0%}" if pd.notna(v) else "–")
        elif c == "valor_mi_eur":
            d[c] = d[c].map(lambda v: f"€{v:.1f} mi" if pd.notna(v) and v > 0 else "–")
        elif c in ("minutos", "gols", "assist"):
            d[c] = d[c].astype(int)
    return d.to_markdown(index=False)


if __name__ == "__main__":
    main()
