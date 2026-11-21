"""Épocas do Brasileirão: o ano de corte é escolhido pelos dados.

Para cada temporada (2003-2025): gols por jogo, vitória do mandante, empates, equilíbrio (desvio do aproveitamento
entre clubes) e aproveitamento do campeão. Padronizo as cinco medidas e procuro o ano que melhor separa a série em
"antes" e "depois" (menor variação dentro de cada lado). Depois mostro as duas visões: histórico completo e por época.

Uso: .venv/bin/python scripts/epocas.py -> relatorios/epocas.md (+ gráfico)
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from cores import cor

ROOT = Path(__file__).resolve().parent.parent


def main():
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    t = pd.read_sql(f"""SELECT temporada, AVG(gols_mandante + gols_visitante) AS gols_por_jogo,
                               AVG(gols_mandante > gols_visitante) AS vitoria_casa, AVG(gols_mandante = gols_visitante) AS empates
                        FROM partidas WHERE temporada BETWEEN 2003 AND 2025 GROUP BY temporada""", con)
    c = pd.read_sql("SELECT temporada, clube, aproveitamento, posicao FROM classificacao WHERE temporada BETWEEN 2003 AND 2025", con)
    t = t.merge(c.groupby("temporada").aproveitamento.std().rename("desequilibrio"), on="temporada")
    t = t.merge(c[c.posicao == 1].set_index("temporada").aproveitamento.rename("aprov_campeao"), on="temporada")
    cols = ["gols_por_jogo", "vitoria_casa", "empates", "desequilibrio", "aprov_campeao"]
    Z = (t[cols] - t[cols].mean()) / t[cols].std()
    custo = []
    for k in range(4, len(t) - 3):  # pelo menos 4 temporadas de cada lado
        a, b = Z.iloc[:k], Z.iloc[k:]
        custo.append((((a - a.mean()) ** 2).sum().sum() + ((b - b.mean()) ** 2).sum().sum(), int(t.temporada.iloc[k])))
    custo.sort()
    corte = custo[0][1]
    total = ((Z - Z.mean()) ** 2).sum().sum()
    ganho = 1 - custo[0][0] / total
    antes, depois = t[t.temporada < corte], t[t.temporada >= corte]
    comp = pd.DataFrame({"medida": ["gols por jogo", "vitória do mandante", "empates", "desequilíbrio entre clubes (desvio do aproveitamento)", "aproveitamento do campeão"],
                         f"antes de {corte}": [antes[k].mean() for k in cols], f"{corte} em diante": [depois[k].mean() for k in cols]})
    for col in comp.columns[1:]:
        comp[col] = [f"{v:.2f}" if i == 0 else f"{v:.1%}" if i in (1, 2) else f"{v:.1f}" for i, v in enumerate(comp[col])]

    # gráfico das medidas padronizadas com o corte
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for k, nome in zip(cols, ["gols por jogo", "vitória do mandante", "empates", "desequilíbrio", "aproveitamento do campeão"]):
        ax.plot(t.temporada, Z[k], marker="o", ms=3, lw=1.3, label=nome)
    ax.axvline(corte - 0.5, color="#333", ls="--", lw=1)
    ax.text(corte - 0.3, Z.values.max(), f"corte: {corte}", fontsize=9)
    ax.set_ylabel("desvios da média"); ax.legend(frameon=False, fontsize=8, ncol=3)
    ax.set_title("Cinco medidas do campeonato por temporada (padronizadas)", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig(ROOT / "relatorios" / "img" / "epocas.png", dpi=120); plt.close()

    # rankings nas duas visões: aproveitamento médio (clubes com 5+ temporadas no período) e títulos
    def ranking(d):
        g = d.groupby("clube").agg(temporadas=("temporada", "size"), aproveitamento=("aproveitamento", "mean"),
                                   titulos=("posicao", lambda p: int((p == 1).sum())), g4=("posicao", lambda p: int((p <= 4).sum())))
        return g[g.temporadas >= 5].sort_values("aproveitamento", ascending=False).head(10).reset_index()
    r_all, r_a, r_d = ranking(c), ranking(c[c.temporada < corte]), ranking(c[c.temporada >= corte])
    foco = ["Palmeiras", "Flamengo", "Corinthians"]
    cf = c[c.clube.isin(foco)]
    fe = cf.assign(epoca=np.where(cf.temporada < corte, f"antes de {corte}", f"{corte} em diante")) \
        .groupby(["clube", "epoca"]).agg(aproveitamento=("aproveitamento", "mean"), titulos=("posicao", lambda p: int((p == 1).sum())),
                                         temporadas=("temporada", "size")).reset_index()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for cl in foco:
        d = c[c.clube == cl].sort_values("temporada")
        ax.plot(d.temporada, d.aproveitamento, marker="o", ms=3, color=cor(cl) if cl != "Corinthians" else "#111", label=cl, lw=1.6)
    ax.axvline(corte - 0.5, color="#888", ls="--", lw=1)
    ax.set_ylabel("aproveitamento (%)"); ax.legend(frameon=False, fontsize=9)
    ax.set_title("Palmeiras, Flamengo e Corinthians por temporada", loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig(ROOT / "relatorios" / "img" / "epocas_foco.png", dpi=120); plt.close()

    (ROOT / "relatorios" / "epocas.md").write_text(f"""# Épocas do Brasileirão

Gerado por `scripts/epocas.py`. O corte não foi escolhido por mim: é o ano que melhor separa a série de 2003–2025 em duas partes
nas cinco medidas abaixo, juntas. Corte escolhido: **{corte}** (separa {ganho:.0%} da variação total). Os três melhores cortes:
{', '.join(str(a) for _, a in custo[:3])}.

![Medidas](img/epocas.png)

{comp.to_markdown(index=False)}

## Rankings nas duas visões (aproveitamento médio, clubes com 5+ temporadas)

**Histórico completo (2003–2025):**

{r_all.round(1).to_markdown(index=False)}

**Antes de {corte}:**

{r_a.round(1).to_markdown(index=False)}

**{corte} em diante:**

{r_d.round(1).to_markdown(index=False)}

## Palmeiras, Flamengo e Corinthians

![Foco](img/epocas_foco.png)

{fe.round(1).to_markdown(index=False)}
""")
    print(corte, round(ganho, 2), custo[:3]); print(comp.to_string(index=False)); print(fe.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
