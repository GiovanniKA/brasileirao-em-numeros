"""Scouts do Cartola FC por jogador e temporada (2014-2026, sem 2021), do repositório público caRtola (MIT).

Fonte: github.com/henriquepgomide/caRtola, pasta data/01_raw (cópia em data/raw/externos/cartola, só a pasta de dados).
De 2017 em diante cada rodada guarda o acumulado da temporada (fica o maior valor); antes, cada linha é a rodada (soma).
O script decide por temporada: se quase todos os jogadores têm série que só cresce, é acumulado.

Scouts usados: DS desarme (RB "roubada de bola" até 2019), FS falta sofrida, FC falta cometida, FD/FF/FT finalização
defendida/fora/trave, DE defesa (DD "defesa difícil" até 2019), PE passe errado (até 2019), I impedimento.
Saída: data/processed/cartola_temporada.csv (jogador_id nosso, temporada, clube, scouts).
"""
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from externos import chave, ligar  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "externos" / "cartola" / "data" / "01_raw"
API = ROOT / "data" / "raw" / "cartola_api"  # coletar_cartola.py (API oficial, autorizada em 24/11/2026)
SC = {"RB": "DS", "DD": "DE"}  # nomes antigos -> atuais
SIGLA = {"REM": "Remo", "MIR": "Mirassol", "CHA": "Chapecoense", "CFC": "Coritiba", "CSA": "CSA", "FOR": "Fortaleza", "CUI": "Cuiaba",
         "RBB": "Bragantino", "JUV": "Juventude", "SPT": "Sport", "CEA": "Ceara", "GOI": "Goias", "AVA": "Avai", "ACG": "Atletico-GO"}  # completado pelos arquivos
COLS = ["DS", "FS", "FC", "FD", "FF", "FT", "DE", "PE", "I"]
CLUBE = {"atletico mg": "Atletico-MG", "atletico-mg": "Atletico-MG", "athletico pr": "Athletico-PR", "athletico-pr": "Athletico-PR", "atletico pr": "Athletico-PR",
         "atletico-pr": "Athletico-PR", "atletico go": "Atletico-GO", "atletico-go": "Atletico-GO", "botafogo": "Botafogo-RJ", "bragantino": "Bragantino",
         "red bull bragantino": "Bragantino", "sao paulo": "Sao Paulo", "gremio": "Gremio", "vasco": "Vasco", "vitoria": "Vitoria", "ceara": "Ceara",
         "goias": "Goias", "avai": "Avai", "cuiaba": "Cuiaba", "criciuma": "Criciuma", "america mg": "America-MG", "america-mg": "America-MG", "parana": "Parana"}


def nome_clube(n, nossos: set) -> str | None:
    k = chave(n)
    if k in CLUBE:
        return CLUBE[k]
    return next((c for c in nossos if chave(c) == k), None)


def ler_api(ano: int, id_clube: dict) -> pd.DataFrame:
    """Rodadas da API do Cartola: cada arquivo traz os scouts só daquela rodada."""
    linhas = []
    for f in (API / str(ano)).glob("rodada-*.json"):
        d = json.loads(f.read_text())
        sig = {int(k): v["abreviacao"] for k, v in d["clubes"].items()}
        for k, a in d["atletas"].items():
            cid = a.get("clube_id")
            linhas.append({"atleta_id": int(k), "nome": a.get("apelido"), "rodada": d["rodada"], **(a.get("scout") or {}),
                           "clube_nome": id_clube.get(cid) or SIGLA.get(sig.get(cid))})
    return pd.DataFrame(linhas)


def ler_ano(ano: int, id_clube: dict) -> pd.DataFrame | None:
    pasta = RAW / str(ano)
    n_api = len(list((API / str(ano)).glob("rodada-*.json")))
    n_repo = len(list(pasta.glob("rodada-*.csv"))) if pasta.exists() else 0
    if n_api and n_api > n_repo:
        d, acumulado = ler_api(ano, id_clube), False
    elif not pasta.exists():
        return None
    else:
        d, acumulado = ler_repo(ano, pasta, id_clube), None
        if d is None:
            return None
    d = d.rename(columns=SC)
    for c in COLS:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0) if c in d else 0
    d = d.dropna(subset=["atleta_id", "nome"])
    d["rodada"] = pd.to_numeric(d.rodada, errors="coerce")
    # acumulado ou por rodada?
    g = d.sort_values("rodada").groupby("atleta_id")
    if acumulado is None:
        cresce = g.DS.apply(lambda v: v.is_monotonic_increasing).mean() if len(d) else 1
        acumulado = ano >= 2017 or cresce > 0.97
    agg = g[COLS].max() if acumulado else g[COLS].sum()
    meta = g[["nome", "clube_nome"]].last()
    out = agg.join(meta).reset_index()
    out["temporada"] = ano
    return out[(out[COLS[:8]].sum(axis=1) > 0)]


def ler_repo(ano: int, pasta: Path, id_clube: dict) -> pd.DataFrame | None:
    if ano <= 2016:
        s = pd.read_csv(pasta / f"{ano}_scouts_raw.csv")
        j = pd.read_csv(pasta / f"{ano}_jogadores.csv")
        t = pd.read_csv(pasta / f"{ano}_times.csv")
        id_clube.update(dict(zip(t.ID, t.Nome)))
        SIGLA.update(dict(zip(t.Abreviacao, t.Nome)))
        s = s.merge(j[["ID", "Apelido"]].rename(columns={"ID": "AtletaID"}), on="AtletaID", how="left")
        d = s.rename(columns={"AtletaID": "atleta_id", "Apelido": "nome", "Rodada": "rodada"}).assign(clube_nome=[id_clube.get(k) for k in s.ClubeID])
    else:
        arqs = sorted(pasta.glob("rodada-*.csv")) or sorted(pasta.glob("*scouts*.csv"))
        if not arqs:
            return None
        d = pd.concat([pd.read_csv(a, low_memory=False).assign(_r=i) for i, a in enumerate(arqs)], ignore_index=True)
        d.columns = [c.replace("atletas.", "") for c in d.columns]
        rod = "rodada_id" if "rodada_id" in d else ("Rodada" if "Rodada" in d else "_r")
        d = d.rename(columns={"nome": "nome_completo"}).rename(columns={rod: "rodada", "apelido": "nome"})
        cid = d.get("clube_id")
        full = d.get("clube.id.full.name")
        if cid is not None and pd.to_numeric(cid, errors="coerce").isna().all():  # 2017-2018: clube_id é a sigla
            if full is not None:
                ok = full.notna()
                SIGLA.update(dict(zip(cid[ok], full[ok])))
            d["clube_nome"] = (full if full is not None else pd.Series(None, index=d.index)).fillna(cid.map(SIGLA))
            cid = full = None
        if full is not None and cid is not None:  # o nome completo serve para aprender o id; em 2026 vem só a sigla
            ok = full.astype(str).str.len() > 3
            id_clube.update({int(k): v for k, v in zip(pd.to_numeric(cid[ok], errors="coerce"), full[ok]) if pd.notna(k)})
        if cid is not None:  # id conhecido; senão a sigla (em 2026 o "full.name" é a sigla)
            sig = full if full is not None else pd.Series(None, index=d.index)
            d["clube_nome"] = [id_clube.get(int(k)) if pd.notna(k) and int(k) in id_clube else SIGLA.get(g)
                               for k, g in zip(pd.to_numeric(cid, errors="coerce"), sig)]
        elif full is not None:
            d["clube_nome"] = full
    return d


def main():
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    nossos = pd.read_sql("""SELECT DISTINCT t.jogador_id, t.temporada, t.clube, j.nome FROM jogador_temporada t JOIN jogadores j USING (jogador_id)
                            WHERE t.minutos > 0""", con)
    clubes = set(nossos.clube)
    id_clube, partes = {}, []
    for ano in range(2014, 2027):
        d = ler_ano(ano, id_clube)
        if d is None:
            print(ano, "sem dados")
            continue
        d["clube"] = d.clube_nome.map(lambda n: nome_clube(n, clubes) if isinstance(n, str) else None)
        d["jogador_id"] = ligar(d, nossos[nossos.temporada == ano])
        print(ano, f"{len(d)} jogadores no Cartola, {d.jogador_id.notna().sum()} ligados")
        partes.append(d[d.jogador_id.notna()])
    out = pd.concat(partes)
    out["jogador_id"] = out.jogador_id.astype(int)
    out = out.groupby(["jogador_id", "temporada"]).agg({**{c: "sum" for c in COLS}, "clube": "first"}).reset_index()
    out.to_csv(ROOT / "data" / "processed" / "cartola_temporada.csv", index=False)
    print(len(out), "linhas")


if __name__ == "__main__":
    main()
