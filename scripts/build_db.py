"""Monta data/brasileirao.db (SQLite) a partir dos datasets públicos.

Base: leeofernandes1980/brasileirao-dataset (camada silver, 2003-2026, atualizada a cada rodada).
Enriquecimento: adaoduque/Brasileirao_Dataset (arena, técnicos e formações de 2024 e 2025).

Uso:
    .venv/bin/python scripts/build_db.py              # usa o que já está em data/raw
    .venv/bin/python scripts/build_db.py --atualizar  # baixa de novo (rodadas novas de 2026)
"""
import json
import sqlite3
import sys
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

from enriquecer import main as enriquecer

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "brasileirao.db"

LEE = "https://raw.githubusercontent.com/leeofernandes1980/brasileirao-dataset/main/datalake/silver/"
ADAO = "https://raw.githubusercontent.com/adaoduque/Brasileirao_Dataset/master/"
FONTES = {
    **{RAW / "leeofernandes" / f"{t}.parquet": LEE + f"{t}.parquet"
       for t in ["partidas", "gols", "cartoes", "estatisticas", "escalacoes"]},
    RAW / "adaoduque" / "campeonato-brasileiro-full.csv": ADAO + "campeonato-brasileiro-full.csv",
    RAW / "adaoduque" / "brasileirao-2025.json": ADAO + "data/brasileirao-2025.json",
}

# Nomes do JSON de 2025 -> padrão usado no resto da base
NOMES_2025 = {
    "Atlético-MG": "Atletico-MG", "Botafogo": "Botafogo-RJ", "Ceará SC": "Ceara",
    "EC Vitória": "Vitoria", "Grêmio": "Gremio", "Sport Recife": "Sport",
    "São Paulo": "Sao Paulo", "Vasco da Gama": "Vasco",
}
NOMES_LEGADO = {"Paysandu SC": "Paysandu", "Parana Clube": "Parana", "EC Santo Andre": "Santo Andre"}


def nome_legado(clube: str, temporada: int) -> str:
    """Grafias dos gols/cartões 2003-2013 (Sofascore) -> nomes da tabela partidas."""
    c = unicodedata.normalize("NFKD", str(clube)).encode("ascii", "ignore").decode()
    if c == "Gremio Barueri":
        return "Barueri" if temporada <= 2009 else "Gremio Prudente"
    return NOMES_LEGADO.get(c, c)


ENRIQUECER = ["arena", "tecnico_mandante", "tecnico_visitante", "formacao_mandante", "formacao_visitante"]


def baixar(forcar: bool) -> None:
    for destino, url in FONTES.items():
        if forcar or not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            print("baixando", url)
            urllib.request.urlretrieve(url, destino)


def detalhes_adao() -> pd.DataFrame:
    """Arena/técnicos/formações de 2024 (CSV) e 2025 (JSON), chave (temporada, mandante, visitante)."""
    a = pd.read_csv(RAW / "adaoduque" / "campeonato-brasileiro-full.csv")
    a["temporada"] = pd.to_datetime(a["data"], dayfirst=True).dt.year
    a = a[a.temporada == 2024]
    a["arena"] = a["arena"].str.strip()

    j = json.loads((RAW / "adaoduque" / "brasileirao-2025.json").read_text())
    linhas = [{
        "temporada": 2025,
        "mandante": NOMES_2025.get(g["clubs"]["home"], g["clubs"]["home"]),
        "visitante": NOMES_2025.get(g["clubs"]["away"], g["clubs"]["away"]),
        "arena": g.get("stadium"),
        "tecnico_mandante": g["coach"]["home"], "tecnico_visitante": g["coach"]["away"],
        "formacao_mandante": g["formation"]["home"], "formacao_visitante": g["formation"]["away"],
    } for jogos in j.values() for g in jogos]
    cols = ["temporada", "mandante", "visitante", *ENRIQUECER]
    return pd.concat([a[cols], pd.DataFrame(linhas)]).replace("", None)


def corrigir_placares(p: pd.DataFrame) -> None:
    """Athletico-PR 5 x 2 Criciúma em 2003: a fonte dá 4 x 2, mas a própria lista de gols dela tem os 5."""
    p.loc[(p.temporada == 2003) & (p.mandante == "Athletico-PR") & (p.visitante == "Criciuma"), ["gols_mandante", "gols_visitante"]] = [5, 2]


def carregar() -> dict[str, pd.DataFrame]:
    L = RAW / "leeofernandes"
    t = {n: pd.read_parquet(L / f"{n}.parquet")
         for n in ["partidas", "gols", "cartoes", "estatisticas", "escalacoes"]}

    p = t["partidas"].set_index(["temporada", "mandante", "visitante"])
    extra = detalhes_adao().set_index(["temporada", "mandante", "visitante"])
    p.update(extra[ENRIQUECER], overwrite=False)  # só preenche o que está vazio
    p = p.reset_index()
    # Correções conferidas com a ESPN: 2009 R12 foi Flamengo x Botafogo (o returno, R31, foi no Engenhão)
    troca = p.partida_id == 2826
    for a, b in [("mandante", "visitante"), ("gols_mandante", "gols_visitante"), ("estado_mandante", "estado_visitante"),
                 ("tecnico_mandante", "tecnico_visitante"), ("formacao_mandante", "formacao_visitante")]:
        p.loc[troca, [a, b]] = p.loc[troca, [b, a]].values
    corrigir_placares(p)
    p["data"] = p["data"].dt.strftime("%Y-%m-%d")

    # Gols/cartões de 2003-2013 vêm com ID do Sofascore: religa por (temporada, rodada, clube)
    lado = pd.concat([p[["partida_id", "temporada", "rodada", "mandante"]].rename(columns={"mandante": "clube"}),
                      p[["partida_id", "temporada", "rodada", "visitante"]].rename(columns={"visitante": "clube"})])
    lado = lado.drop_duplicates(["temporada", "rodada", "clube"], keep=False)  # só chaves sem ambiguidade
    for tab in ["gols", "cartoes"]:
        df = t[tab]
        df["clube"] = [nome_legado(c, a) for c, a in zip(df.clube, df.temporada)]
        solto = ~df.partida_id.isin(p.partida_id)
        novo = df.loc[solto, ["temporada", "rodada", "clube"]].merge(lado, how="left", on=["temporada", "rodada", "clube"])
        df.loc[solto, "partida_id"] = novo.partida_id.values
        print(f"  {tab}: {solto.sum()} linhas religadas, {df.partida_id.isna().sum()} sem jogo")
    p["vencedor"] = p["vencedor"].replace("-", None)
    t["partidas"] = p

    # Estatísticas 2024+ vêm como "mandante"/"visitante": troca pelo nome do clube
    e = t["estatisticas"].merge(p[["partida_id", "mandante", "visitante"]], on="partida_id", how="left")
    e["clube"] = e["clube"].mask(e["clube"] == "mandante", e["mandante"]).mask(e["clube"] == "visitante", e["visitante"])
    t["estatisticas"] = e.drop(columns=["mandante", "visitante"])

    t["cartoes"]["minuto"] = t["cartoes"]["minuto"].mask(t["cartoes"]["minuto"] < 0)  # -1/-5 = minuto desconhecido
    t["gols"]["tipo_de_gol"] = t["gols"]["tipo_de_gol"].replace({"Penalty": "Pênalti"}).fillna("Normal")
    return t


VIEWS = """
-- Uma linha por clube por partida encerrada
CREATE VIEW jogos_clube AS
SELECT temporada, rodada, data, partida_id, mandante AS clube, visitante AS adversario, 1 AS em_casa,
       gols_mandante AS gols_pro, gols_visitante AS gols_contra
FROM partidas WHERE status IS NULL OR status = 'finished'
UNION ALL
SELECT temporada, rodada, data, partida_id, visitante, mandante, 0,
       gols_visitante, gols_mandante
FROM partidas WHERE status IS NULL OR status = 'finished';

-- Tabela por temporada (critérios: pontos, vitórias, saldo, gols pró), com os pontos dados ou tirados pelo STJD.
-- Santa Cruz (2016) e Sport (2018) ficam de fora: a punição veio depois do campeonato e a tabela publicada não mudou.
-- O aproveitamento é só o de campo. Em 2026, Mirassol e Grêmio empataram em tudo e o Grêmio ficou atrás pelos cartões amarelos.
-- shortcut: esse desempate está fixo aqui, calcular dos cartões quando outro ano empatar até os gols pró
CREATE VIEW classificacao AS
WITH stjd(ano, time, ajuste) AS (VALUES
    (2003, 'Sao Caetano', 3), (2003, 'Internacional', 2), (2003, 'Corinthians', 2), (2003, 'Juventude', 3),
    (2003, 'Fluminense', 2), (2003, 'Ponte Preta', -1), (2003, 'Paysandu', -8),
    (2004, 'Sao Caetano', -24),
    (2005, 'Vasco', 2), (2005, 'Brasiliense', -1),
    (2010, 'Gremio Prudente', -3),
    (2013, 'Flamengo', -4), (2013, 'Portuguesa', -4))
SELECT temporada, clube,
       COUNT(*) AS jogos,
       SUM(gols_pro > gols_contra) AS vitorias,
       SUM(gols_pro = gols_contra) AS empates,
       SUM(gols_pro < gols_contra) AS derrotas,
       SUM(gols_pro) AS gols_pro, SUM(gols_contra) AS gols_contra,
       SUM(gols_pro) - SUM(gols_contra) AS saldo,
       SUM(3 * (gols_pro > gols_contra) + (gols_pro = gols_contra)) + COALESCE(MAX(ajuste), 0) AS pontos,
       ROUND(100.0 * SUM(3 * (gols_pro > gols_contra) + (gols_pro = gols_contra)) / (3 * COUNT(*)), 1) AS aproveitamento,
       RANK() OVER (PARTITION BY temporada ORDER BY
           SUM(3 * (gols_pro > gols_contra) + (gols_pro = gols_contra)) + COALESCE(MAX(ajuste), 0) DESC,
           SUM(gols_pro > gols_contra) DESC,
           SUM(gols_pro) - SUM(gols_contra) DESC,
           SUM(gols_pro) DESC,
           temporada = 2026 AND clube = 'Gremio') AS posicao,
       COALESCE(MAX(ajuste), 0) AS ajuste_stjd
FROM jogos_clube LEFT JOIN stjd ON ano = temporada AND time = clube GROUP BY temporada, clube;
"""

INDICES = """
CREATE UNIQUE INDEX ix_partidas ON partidas(partida_id);
CREATE INDEX ix_partidas_temp ON partidas(temporada, rodada);
CREATE INDEX ix_gols ON gols(partida_id);
CREATE INDEX ix_cartoes ON cartoes(partida_id);
CREATE INDEX ix_estat ON estatisticas(partida_id);
CREATE INDEX ix_escal ON escalacoes(partida_id);
"""


def main() -> None:
    baixar("--atualizar" in sys.argv)
    tabelas = carregar()
    DB.unlink(missing_ok=True)
    with sqlite3.connect(DB) as con:
        for nome, df in tabelas.items():
            df.to_sql(nome, con, index=False)
        con.executescript(INDICES + VIEWS)
        for nome in [*tabelas, "classificacao"]:
            print(f"{nome:14} {con.execute(f'SELECT COUNT(*) FROM {nome}').fetchone()[0]:>7} linhas")
        enriquecer(con)
    print("ok ->", DB.relative_to(ROOT))


if __name__ == "__main__":
    main()
