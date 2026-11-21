"""Quanto do desempenho de um clube se repete de uma temporada para a seguinte, e por quê.

- Persistência: aproveitamento no ano t+1 contra o ano t (clubes que jogaram a Série A nos dois anos).
  A inclinação b é a fração que se repete; 1 - b é o quanto "esquecer" na virada.
- Por época: a persistência mudou ao longo do tempo?
- Por continuidade do elenco: clubes que mantiveram a base repetem mais? (fatia dos minutos do ano t+1
  jogada por quem já estava no clube em t; escalações completas a partir de 2013)

Uso: .venv/bin/python scripts/virada_temporada.py  -> relatorios/virada_temporada.md (+ gráfico)
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CORES = {"Palmeiras": "#006437", "Flamengo": "#C3281E", "Corinthians": "#111111"}


def reta(x, y):
    """Inclinação, intercepto e erro-padrão da inclinação (mínimos quadrados)."""
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    se = np.sqrt(res.var(ddof=2) / ((x - x.mean()) ** 2).sum())
    return b, a, se


def main() -> None:
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    c = pd.read_sql("SELECT temporada, clube, aproveitamento, posicao FROM classificacao WHERE temporada < 2026", con)
    nxt = c.assign(temporada=c.temporada - 1).rename(columns={"aproveitamento": "aprov_seg", "posicao": "pos_seg"})
    p = c.merge(nxt, on=["temporada", "clube"])  # clubes com Série A em t e t+1
    s = []

    b, a, se = reta(p.aproveitamento.values, p.aprov_seg.values)
    r = p.aproveitamento.corr(p.aprov_seg)
    s.append(f"""## 1. Quanto se repete

{len(p)} pares de temporadas seguidas na Série A (2003–2025). Correlação do aproveitamento entre um ano e o seguinte: **{r:.2f}**.
Inclinação: **{b:.2f} ± {2 * se:.2f}**. Ou seja, de cada 10 pontos percentuais que um clube estava acima da média, cerca de {10 * b:.0f} continuam no ano seguinte
e {10 * (1 - b):.0f} somem. Na linguagem do Elo, isso é uma regressão à média de **{1 - b:.0%}** na virada (o Elo atual usa 33%, escolhido pelo teste).""")

    # parte do que "some" é só sorte do ano t: 38 jogos medem a força com ruído
    jg = pd.read_sql("""SELECT temporada, clube, 3 * (gols_pro > gols_contra) + (gols_pro = gols_contra) AS pts
                        FROM jogos_clube WHERE temporada < 2026""", con)
    ruido = jg.groupby(["temporada", "clube"]).pts.agg(lambda x: x.var() / len(x)).mean() * (100 / 3) ** 2  # variância do acaso no aproveitamento
    total = c.groupby("temporada").aproveitamento.var().mean()
    conf = 1 - ruido / total  # fração da variação entre clubes que é força de verdade
    real = b / conf
    s.append(f"""### Quanto disso é sorte

Mesmo com a força constante, 38 jogos têm acaso: o desvio do aproveitamento só por sorte é de cerca de {np.sqrt(ruido):.1f} pontos percentuais,
contra {np.sqrt(total):.1f} de diferença típica entre clubes. Então só {conf:.0%} da diferença de aproveitamento numa temporada é força; o resto é sorte,
que naturalmente não se repete. Descontando a sorte, a força que passa de um ano para o outro é **{real:.2f}**, isto é, uma perda real de **{1 - real:.0%}**
na virada. Esse é o número comparável à regressão do Elo (33%), porque o Elo já filtra parte da sorte ao acumular jogos.""")

    # por época
    linhas = []
    for nome, ini, fim in [("2003–2009", 2003, 2009), ("2010–2017", 2010, 2017), ("2018–2025", 2018, 2025)]:
        q = p[p.temporada.between(ini, fim - 1)]
        bb, _, ss = reta(q.aproveitamento.values, q.aprov_seg.values)
        linhas.append({"época": nome, "pares": len(q), "persistência": f"{bb:.2f} ± {2 * ss:.2f}", "esquecer na virada": f"{1 - bb:.0%}"})
    s.append("## 2. Por época\n\n" + pd.DataFrame(linhas).to_markdown(index=False)
             + "\n\nFaixas que se sobrepõem indicam que a diferença entre épocas pode ser acaso.")

    # continuidade do elenco
    e = pd.read_sql("""SELECT p.temporada, e.clube, e.jogador_id, SUM(e.minutos) AS minutos
                       FROM escalacoes_espn e JOIN partidas p USING (partida_id)
                       WHERE p.temporada >= 2013 AND e.minutos > 0 GROUP BY 1, 2, 3""", con)
    antes = e[["temporada", "clube", "jogador_id"]].assign(temporada=e.temporada + 1, estava=1)
    m = e.merge(antes, on=["temporada", "clube", "jogador_id"], how="left").fillna({"estava": 0})
    cont = m.groupby(["temporada", "clube"]).apply(lambda d: (d.minutos * d.estava).sum() / d.minutos.sum(), include_groups=False)
    cont = cont.rename("continuidade").reset_index().assign(temporada=lambda d: d.temporada - 1)  # continuidade de t para t+1
    q = p.merge(cont, on=["temporada", "clube"])
    q["dev"] = q.aproveitamento - q.groupby("temporada").aproveitamento.transform("mean")
    q["dev_seg"] = q.aprov_seg - q.groupby("temporada").aprov_seg.transform("mean")
    corte = q.continuidade.median()
    linhas = []
    for nome, g in [(f"manteve a base (≥ {corte:.0%} dos minutos)", q[q.continuidade >= corte]),
                    (f"trocou muito (< {corte:.0%})", q[q.continuidade < corte])]:
        bb, _, ss = reta(g.dev.values, g.dev_seg.values)
        linhas.append({"grupo": nome, "pares": len(g), "persistência": f"{bb:.2f} ± {2 * ss:.2f}", "esquecer na virada": f"{1 - bb:.0%}"})
    X = np.column_stack([np.ones(len(q)), q.dev, q.dev * (q.continuidade - q.continuidade.mean())])
    beta, *_ = np.linalg.lstsq(X, q.dev_seg, rcond=None)
    res = q.dev_seg - X @ beta
    se_b = np.sqrt(res.var(ddof=3) * np.linalg.inv(X.T @ X)[2, 2])
    s.append(f"""## 3. Continuidade do elenco (2013–2025)

Continuidade = fatia dos minutos da temporada seguinte jogada por quem já estava no clube. Mediana: {corte:.0%}.

{pd.DataFrame(linhas).to_markdown(index=False)}

Em modelo contínuo, cada 10 pontos percentuais a mais de continuidade mudam a persistência em {0.1 * beta[2]:+.2f} ± {0.2 * se_b:.2f}.
{"A faixa inclui zero: manter a base não aparece como fator de repetição nesses dados." if abs(beta[2]) < 2 * se_b else "A faixa não inclui zero: a continuidade do elenco muda a repetição."}""")

    # clubes em foco
    foco = []
    for clube in CORES:
        g = q[q.clube == clube].sort_values("temporada")
        foco.append({"clube": clube, "pares": len(g), "continuidade média": f"{g.continuidade.mean():.0%}",
                     "aproveitamento médio": f"{g.aproveitamento.mean():.1f}%",
                     "variação média ano a ano": f"{(g.aprov_seg - g.aproveitamento).abs().mean():.1f} p.p."})
    s.append("## 4. Palmeiras, Flamengo e Corinthians\n\n" + pd.DataFrame(foco).to_markdown(index=False))

    # gráfico
    fig, ax = plt.subplots(figsize=(6.5, 6))
    ax.scatter(p.aproveitamento, p.aprov_seg, s=14, color="#b8b8b8", label="outros clubes")
    for clube, cor in CORES.items():
        g = p[p.clube == clube]
        ax.scatter(g.aproveitamento, g.aprov_seg, s=34, color=cor, label=clube, edgecolor="white", linewidth=0.5)
    xs = np.linspace(p.aproveitamento.min(), p.aproveitamento.max(), 10)
    ax.plot(xs, a + b * xs, color="#555", lw=1.2, label=f"tendência (inclinação {b:.2f})")
    ax.plot(xs, xs, color="#999", lw=0.8, ls="--", label="repetição total")
    ax.set_xlabel("aproveitamento no ano (%)"); ax.set_ylabel("aproveitamento no ano seguinte (%)")
    ax.set_title("Quanto se repete de um ano para o outro, Série A 2003–2025", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig(ROOT / "relatorios" / "img" / "virada_temporada.png", dpi=120); plt.close()

    (ROOT / "relatorios" / "virada_temporada.md").write_text(
        "# Virada de temporada\n\nGerado por `scripts/virada_temporada.py`. Base para decidir quanto o Elo deve \"esquecer\" "
        "de uma temporada para a outra, e por quê.\n\n![Persistência](img/virada_temporada.png)\n\n" + "\n\n".join(s) + "\n")
    print("\n\n".join(s))


if __name__ == "__main__":
    main()
