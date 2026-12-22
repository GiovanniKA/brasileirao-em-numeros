"""Gera relatorios/panorama.md (+ gráficos em relatorios/img) a partir de data/brasileirao.db.

Uso: .venv/bin/python scripts/panorama.py
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "relatorios"
IMG = OUT / "img"
IMG.mkdir(parents=True, exist_ok=True)
con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
FIM = "(status IS NULL OR status = 'finished')"


def q(sql: str) -> pd.DataFrame:
    return pd.read_sql(sql, con)


def grafico(nome: str, titulo: str, ylabel: str) -> str:
    plt.title(titulo, loc="left", fontsize=12)
    plt.ylabel(ylabel)
    plt.grid(axis="y", alpha=0.3)
    plt.gca().spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(IMG / f"{nome}.png", dpi=120)
    plt.close()
    return f"![{titulo}](img/{nome}.png)"


def md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


s = []  # seções do relatório

# 1. Tendências do campeonato -------------------------------------------------
t = q(f"""SELECT temporada, AVG(gols_mandante + gols_visitante) AS gols_por_jogo,
       100.0 * AVG(gols_mandante > gols_visitante) AS casa,
       100.0 * AVG(gols_mandante = gols_visitante) AS empate,
       100.0 * AVG(gols_mandante < gols_visitante) AS fora
FROM partidas WHERE {FIM} GROUP BY temporada""")
plt.figure(figsize=(9, 3.6))
plt.plot(t.temporada, t.gols_por_jogo, marker="o", color="#2b6cb0")
g1 = grafico("gols_por_jogo", "Média de gols por jogo", "gols")
plt.figure(figsize=(9, 3.6))
for c, cor in [("casa", "#2f855a"), ("empate", "#a0aec0"), ("fora", "#c53030")]:
    plt.plot(t.temporada, t[c], marker="o", label=c, color=cor)
plt.legend(frameon=False)
g2 = grafico("resultados", "Resultados por mando (% dos jogos)", "%")
a, b = t[t.temporada <= 2009], t[t.temporada.between(2015, 2025)]
s.append(f"""## 1. Tendências do campeonato

{g1}

O campeonato ficou mais travado: média de **{a.gols_por_jogo.mean():.2f}** gols por jogo em 2003–2009 contra **{b.gols_por_jogo.mean():.2f}** em 2015–2025. O piso foi {t.loc[t.gols_por_jogo.idxmin(), 'temporada']} ({t.gols_por_jogo.min():.2f}); 2026 está em {t.iloc[-1].gols_por_jogo:.2f}, a maior média desde 2009.

{g2}

O mandante vence **{t.casa.mean():.0f}%** dos jogos e o visitante **{t.fora.mean():.0f}%**. Em 2020 (sem público, pandemia) a vitória em casa caiu para {t.set_index('temporada').casa[2020]:.0f}%, mas 2017 já tinha sido mais baixo ({t.set_index('temporada').casa[2017]:.0f}%), então a torcida explica só parte do efeito.""")

# 2. Equilíbrio ------------------------------------------------------------------
e = q("""SELECT temporada,
       MAX(CASE WHEN posicao = 1 THEN pontos END) - MAX(CASE WHEN posicao = 2 THEN pontos END) AS vantagem_campeao,
       MAX(CASE WHEN posicao = 1 THEN aproveitamento END) AS aproveitamento_campeao,
       MAX(pontos) - MIN(pontos) AS amplitude
FROM classificacao WHERE temporada < 2026 GROUP BY temporada""")
plt.figure(figsize=(9, 3.6))
plt.bar(e.temporada, e.aproveitamento_campeao, color="#2b6cb0")
plt.ylim(50, 90)
g3 = grafico("aproveitamento_campeao", "Aproveitamento do campeão (%) — eixo começa em 50", "%")
tit = q("SELECT clube, COUNT(*) AS titulos, GROUP_CONCAT(temporada, ', ') AS anos FROM classificacao WHERE posicao = 1 AND temporada < 2026 GROUP BY clube ORDER BY titulos DESC")
s.append(f"""## 2. Campeões e equilíbrio

{md(tit)}

{g3}

Maior folga do campeão: {e.loc[e.vantagem_campeao.idxmax(), 'temporada']} ({e.vantagem_campeao.max()} pontos). Menor: {e.loc[e.vantagem_campeao.idxmin(), 'temporada']} ({e.vantagem_campeao.min()}). Aproveitamento médio do campeão: {e.aproveitamento_campeao.mean():.1f}%; o recorde é {e.loc[e.aproveitamento_campeao.idxmax(), 'temporada']} ({e.aproveitamento_campeao.max():.1f}%).""")

# 3. Clubes ----------------------------------------------------------------------
h = q("""SELECT clube, COUNT(*) AS temporadas, SUM(jogos) AS jogos, SUM(pontos) AS pontos,
       ROUND(100.0 * SUM(pontos - ajuste_stjd) / (3 * SUM(jogos)), 1) AS aproveitamento, SUM(saldo) AS saldo,
       SUM(posicao <= 4) AS g4
FROM classificacao WHERE temporada < 2026 GROUP BY clube ORDER BY pontos DESC LIMIT 15""")
c = q(f"""SELECT clube,
       ROUND(100.0 * SUM(CASE WHEN em_casa THEN 3*(gols_pro>gols_contra)+(gols_pro=gols_contra) END) / (3.0 * SUM(em_casa)), 1) AS aprov_casa,
       ROUND(100.0 * SUM(CASE WHEN NOT em_casa THEN 3*(gols_pro>gols_contra)+(gols_pro=gols_contra) END) / (3.0 * SUM(1 - em_casa)), 1) AS aprov_fora
FROM jogos_clube WHERE temporada BETWEEN 2015 AND 2025 GROUP BY clube HAVING COUNT(*) >= 190""")
c["diferenca"] = c.aprov_casa - c.aprov_fora
c = c.sort_values("diferenca", ascending=False)
s.append(f"""## 3. Clubes

**Tabela histórica 2003–2025** (15 primeiros, pontos somados):

{md(h)}

**Quem mais depende do mando** (2015–2025, clubes com 5+ temporadas):

{md(pd.concat([c.head(5), c.tail(3)]))}""")

# 4. Jogadores e gols -------------------------------------------------------------
art = q("SELECT atleta, COUNT(*) AS gols, SUM(tipo_de_gol = 'Pênalti') AS penaltis, MIN(temporada) || '–' || MAX(temporada) AS periodo FROM gols WHERE tipo_de_gol != 'Gol Contra' GROUP BY atleta ORDER BY gols DESC LIMIT 15")
m = q("SELECT minuto FROM gols WHERE minuto IS NOT NULL AND temporada < 2026")
faixas = pd.cut(m.minuto, [0, 15, 30, 45, 60, 75, 90, 200], labels=["1–15", "16–30", "31–45+", "46–60", "61–75", "76–90", "90+"], right=True, include_lowest=True)
f = faixas.value_counts(sort=False)
plt.figure(figsize=(9, 3.6))
plt.bar(f.index.astype(str), 100 * f / f.sum(), color="#2b6cb0")
g4 = grafico("gols_por_minuto", "Quando saem os gols (% do total, 2003–2025)", "%")
pen = q("SELECT temporada, 100.0 * AVG(tipo_de_gol = 'Pênalti') AS pct_penalti FROM gols WHERE temporada < 2026 GROUP BY temporada")
s.append(f"""## 4. Jogadores e gols

**Artilharia acumulada** (apelidos curtos como "Souza" e "Alex" podem juntar jogadores diferentes; falta um ID de atleta):

{md(art)}

{g4}

O segundo tempo concentra **{100 * f.iloc[3:].sum() / f.sum():.0f}%** dos gols. Pênaltis eram {pen.pct_penalti.iloc[:5].mean():.1f}% dos gols em 2003–2007 e passaram a {pen.pct_penalti.iloc[-5:].mean():.1f}% em 2021–2025 (efeito provável do VAR, adotado em 2019).""")

# 5. Cartões ----------------------------------------------------------------------
k = q(f"""SELECT p.temporada, 1.0 * SUM(c.cartao = 'Amarelo') / COUNT(DISTINCT p.partida_id) AS amarelos,
       1.0 * SUM(c.cartao = 'Vermelho') / COUNT(DISTINCT p.partida_id) AS vermelhos
FROM partidas p LEFT JOIN cartoes c USING (partida_id) WHERE p.{FIM.strip('()')} AND p.temporada < 2026 GROUP BY p.temporada""")
plt.figure(figsize=(9, 3.6))
plt.plot(k.temporada, k.amarelos, marker="o", color="#d69e2e", label="amarelos")
plt.plot(k.temporada, k.vermelhos * 10, marker="o", color="#c53030", label="vermelhos ×10")
plt.legend(frameon=False)
g5 = grafico("cartoes", "Cartões por jogo", "cartões")
s.append(f"""## 5. Disciplina

{g5}

Média de {k.amarelos.mean():.1f} amarelos e {k.vermelhos.mean():.2f} vermelhos por jogo no período.""")

# 6. 2026 ---------------------------------------------------------------------------
atual = q("SELECT posicao, clube, jogos, pontos, vitorias, empates, derrotas, saldo, aproveitamento FROM classificacao WHERE temporada = 2026 ORDER BY posicao")
rod = q("SELECT MAX(rodada) AS r FROM partidas WHERE temporada = 2026 AND status = 'finished'").r[0]
s.append(f"""## 6. Temporada 2026 (até a rodada {rod})

{md(atual)}""")

# -------------------------------------------------------------------------------------
cab = """# Panorama do Brasileirão 2003–2026

Gerado por `scripts/panorama.py` a partir de `data/brasileirao.db`. Série A, pontos corridos.

**Limites dos dados:** a classificação é calculada pelos placares, com os pontos dados ou tirados pelo STJD (ex.: 2013); o aproveitamento é só o de campo. Em 2026 os eventos de gol estão incompletos (cerca de 56% dos gols têm autor) e não há arena nem técnico. Escalações só existem a partir de 2024.
"""
(OUT / "panorama.md").write_text(cab + "\n\n" + "\n\n".join(s) + "\n")
print("ok -> relatorios/panorama.md")
