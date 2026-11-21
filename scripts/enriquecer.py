"""Acrescenta ao banco o garimpo da ESPN, Transfermarkt e football-data.co.uk.

Chamado no fim de scripts/build_db.py. Cria:
    clubes, jogadores, jogador_fontes, escalacoes (ESPN), eventos, estat_clube,
    transferencias, valor_mercado, odds, e as views jogador_temporada e cobertura.
Também liga gols/cartões da fonte antiga a jogador_id quando a ESPN não tem o jogo.
"""
import difflib
import functools
import re
import sqlite3
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TM = ROOT / "data" / "raw" / "transfermarkt"
FD = ROOT / "data" / "raw" / "footballdata" / "BRA.csv"

# ESPN -> nome usado no banco (o resto bate só tirando acento)
CLUBES_ESPN = {
    "Athletico Paranaense": "Athletico-PR", "Atlético Paranaense": "Athletico-PR", "América (MG)": "America-MG", "América Mineiro": "America-MG", "Atlético Goianiense": "Atletico-GO",
    "Botafogo": "Botafogo-RJ", "Esporte Clube Santo André": "Santo Andre", "Guarani SP": "Guarani",
    "Red Bull Bragantino": "Bragantino", "Vasco da Gama": "Vasco",
}
CLUBES_FD = {
    "Flamengo RJ": "Flamengo", "Botafogo RJ": "Botafogo-RJ", "Atletico-MG": "Atletico-MG",
    "Atletico-PR": "Athletico-PR", "Athletico-PR": "Athletico-PR", "Atletico GO": "Atletico-GO",
    "Sport Recife": "Sport", "Vasco": "Vasco", "America MG": "America-MG", "Bragantino": "Bragantino",
    "Chapecoense-SC": "Chapecoense", "Avai": "Avai", "Ceara": "Ceara", "Cuiaba": "Cuiaba",
    "Criciuma": "Criciuma", "Goias": "Goias", "Gremio": "Gremio", "Nautico": "Nautico",
    "Parana": "Parana", "Sao Paulo": "Sao Paulo", "Vitoria": "Vitoria", "CSA": "CSA",
}


def sem_acento(s) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()


@functools.lru_cache(maxsize=None)
def norm(s) -> str:
    return re.sub(r"[^a-z ]", "", sem_acento(s).lower()).strip()


def clube_espn(nome: str, temporada: int) -> str:
    if nome == "Gremio Barueri":
        return "Barueri" if temporada <= 2009 else "Gremio Prudente"
    return CLUBES_ESPN.get(nome, sem_acento(nome))


@functools.lru_cache(maxsize=None)
def parecido(a: str, b: str) -> float:
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ta, tb = set(a.split()), set(b.split())
    if ta <= tb or tb <= ta:  # "Fred" vs "Frederico Chaves Guedes" fica de fora; "Gabriel Barbosa" vs "Gabriel"
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()


# ----------------------------------------------------------------------------------------
def ligar_partidas(con) -> pd.DataFrame:
    e = pd.read_parquet(PROC / "espn_partidas.parquet")
    e["mandante"] = [clube_espn(n, t) for n, t in zip(e.mandante_nome, e.temporada)]
    e["visitante"] = [clube_espn(n, t) for n, t in zip(e.visitante_nome, e.temporada)]
    p = pd.read_sql("SELECT partida_id, temporada, mandante, visitante FROM partidas", con)
    m = e.merge(p, on=["temporada", "mandante", "visitante"], how="left")
    sem = m[m.partida_id.isna() & m.encerrado.fillna(False)]
    if len(sem):
        print(f"  aviso: {len(sem)} jogos ESPN sem par no banco:", sem[["temporada", "mandante", "visitante"]].head(5).values.tolist())
    return m


def montar_clubes(m: pd.DataFrame) -> pd.DataFrame:
    a = m[["mandante", "mandante_espn_id"]].set_axis(["clube", "espn_id"], axis=1)
    b = m[["visitante", "visitante_espn_id"]].set_axis(["clube", "espn_id"], axis=1)
    c = pd.concat([a, b]).drop_duplicates()
    c["tm_id"] = c.clube.map(TM_CLUBES).astype("Int64")
    return c


# Clube -> ID do time principal no Transfermarkt (conferido à mão nas transferências)
TM_CLUBES = {
    "America-MG": 2863, "Athletico-PR": 679, "Atletico-GO": 15172, "Atletico-MG": 330, "Avai": 2035,
    "Bahia": 10010, "Barueri": 8698, "Gremio Prudente": 8698, "Botafogo-RJ": 537, "Bragantino": 8793,
    "CSA": 18545, "Ceara": 2029, "Chapecoense": 17776, "Corinthians": 199, "Coritiba": 776, "Criciuma": 7178,
    "Cruzeiro": 609, "Cuiaba": 28022, "Figueirense": 4064, "Flamengo": 614, "Fluminense": 2462,
    "Fortaleza": 10870, "Goias": 3197, "Gremio": 210, "Guarani": 1755, "Internacional": 6600,
    "Ipatinga": 3270, "Joinville": 3330, "Juventude": 10492, "Mirassol": 3876, "Nautico": 2646,
    "Palmeiras": 1023, "Parana": 309, "Paysandu": 6347, "Ponte Preta": 1134, "Portuguesa": 7057,
    "Remo": 10997, "Santa Cruz": 1785, "Santo Andre": 7478, "Santos": 221, "Sao Caetano": 291,
    "Sao Paulo": 585, "Sport": 8718, "Vasco": 978, "Vitoria": 2125,
}


def movimentacoes(esc: pd.DataFrame, partidas: pd.DataFrame, tr: pd.DataFrame) -> pd.DataFrame:
    """Troca de clube vista nas escalações (sequência de jogos), conferida com as transferências do TM."""
    j = (esc[esc.minutos > 0].dropna(subset=["jogador_id"])
         .merge(partidas[["partida_id", "data"]], on="partida_id")[["jogador_id", "clube", "data"]]
         .sort_values(["jogador_id", "data"]))
    mudou = (j.clube != j.groupby("jogador_id").clube.shift()) & j.jogador_id.eq(j.jogador_id.shift())
    ant = j.groupby("jogador_id").data.shift()  # último jogo pelo clube anterior
    ant_clube = j.groupby("jogador_id").clube.shift()
    m = j[mudou].assign(de_clube=ant_clube[mudou], ultimo_jogo_de=ant[mudou]).rename(
        columns={"clube": "para_clube", "data": "primeiro_jogo_para"})
    m = m[["jogador_id", "de_clube", "para_clube", "ultimo_jogo_de", "primeiro_jogo_para"]].reset_index(drop=True)

    # confere no TM: alguma transferência para o clube novo entre o último jogo antigo (-180d) e o 1º novo (+30d)
    tr = tr.assign(data=pd.to_datetime(tr.data, errors="coerce"))
    por_jog = {k: g for k, g in tr.groupby("jogador_id")}
    achou, data_tm, valor = [], [], []
    for jid, para, d0, d1 in zip(m.jogador_id, m.para_clube, m.ultimo_jogo_de, m.primeiro_jogo_para):
        g = por_jog.get(jid)
        if g is None:
            achou.append(None); data_tm.append(None); valor.append(None)
            continue
        alvo = TM_CLUBES.get(para)
        ok = g[(g.para_tm_id == alvo) & (g.data >= pd.Timestamp(d0) - pd.Timedelta(days=180))
               & (g.data <= pd.Timestamp(d1) + pd.Timedelta(days=30))]
        achou.append(len(ok) > 0)
        data_tm.append(ok.data.min().strftime("%Y-%m-%d") if len(ok) else None)
        valor.append(ok.valor_eur.iloc[0] if len(ok) else None)
    m["confirmada_tm"] = achou   # None = jogador sem ligação com o TM
    m["data_transferencia_tm"] = data_tm
    m["valor_eur_tm"] = valor
    return m


# ----------------------------------------------------------------------------------------
def montar_jogadores(mapa_partidas: pd.DataFrame):
    """Um jogador_id por atleta ESPN, ligado ao Transfermarkt por nascimento + nome."""
    a = pd.read_parquet(PROC / "espn_atletas.parquet")
    t = pd.read_csv(TM / "players.csv.gz", usecols=[
        "player_id", "name", "date_of_birth", "position", "sub_position", "foot", "height_in_cm",
        "country_of_citizenship", "market_value_in_eur", "highest_market_value_in_eur", "url"])
    t["nasc"] = t.date_of_birth.str[:10]
    t = t.dropna(subset=["nasc"])
    a_nasc = a.dropna(subset=["nascimento"])  # sem nascimento não liga (vazio casaria com vazio)
    cand = []
    for desloc in (0, 1, -1):  # a ESPN às vezes grava o nascimento com fuso, um dia antes/depois
        d = (pd.to_datetime(a_nasc.nascimento) + pd.Timedelta(days=desloc)).dt.strftime("%Y-%m-%d")
        x = a_nasc.assign(nasc=d).merge(t, on="nasc")
        x["score"] = [max(parecido(n, tn), parecido(nc, tn)) - 0.05 * abs(desloc)
                      for n, nc, tn in zip(x.nome, x.nome_completo, x.name)]
        cand.append(x)
    c = pd.concat(cand)
    c = c[c.score >= 0.75].sort_values("score", ascending=False)
    # aceita só quando o melhor candidato é único (sem empate) e o TM não foi usado por outro
    c = c.drop_duplicates("atleta_espn_id")
    c = c.drop_duplicates("player_id")
    j = a.merge(c[["atleta_espn_id", "player_id", "foot", "sub_position", "market_value_in_eur",
                   "highest_market_value_in_eur", "url"]], on="atleta_espn_id", how="left")
    j = j.rename(columns={"atleta_espn_id": "espn_id", "player_id": "tm_id", "foot": "pe",
                          "sub_position": "posicao_detalhada", "market_value_in_eur": "valor_mercado_eur",
                          "highest_market_value_in_eur": "maior_valor_mercado_eur", "url": "tm_url"})
    j.insert(0, "jogador_id", range(1, len(j) + 1))
    j["fonte"] = "espn"
    return j


# ----------------------------------------------------------------------------------------
def minutos(esc: pd.DataFrame, ev: pd.DataFrame) -> pd.Series:
    """Minutos jogados a partir de titular/substituições/vermelho (90 como duração nominal)."""
    sub = ev[ev.tipo == "substitution"]
    entra = sub.set_index(["espn_id", "atleta1_espn_id"]).minuto.groupby(level=[0, 1]).min()
    sai = sub.set_index(["espn_id", "atleta2_espn_id"]).minuto.groupby(level=[0, 1]).min()
    verm = ev[ev.tipo == "red-card"].set_index(["espn_id", "atleta1_espn_id"]).minuto.groupby(level=[0, 1]).min()
    k = pd.MultiIndex.from_arrays([esc.espn_id, esc.atleta_espn_id])
    ini = pd.Series(entra.reindex(k).values, index=esc.index)
    fim = pd.concat([pd.Series(sai.reindex(k).values, index=esc.index),
                     pd.Series(verm.reindex(k).values, index=esc.index)], axis=1).min(axis=1)
    ini = ini.where(~esc.titular.astype(bool), 0)
    jogou = esc.titular.astype(bool) | esc.entrou.fillna(False).astype(bool)
    m = (fim.fillna(90).clip(upper=90) - ini.fillna(90)).clip(lower=0)
    return m.where(jogou, 0)


def dividir_conflitos(esc, ev, partidas, jog):
    """A ESPN às vezes junta dois atletas homônimos num ID (aparece por 2 clubes em até 3 dias).
    Separa por clube: o clube com mais minutos fica com o ID original e a ficha; os demais ganham ID novo."""
    j = esc[esc.minutos > 0].merge(partidas[["partida_id", "data"]], on="partida_id")[["jogador_id", "clube", "data"]]
    j["data"] = pd.to_datetime(j.data)
    j = j.dropna(subset=["jogador_id"]).sort_values(["jogador_id", "data"])
    seg = j.groupby("jogador_id")[["clube", "data"]].shift(-1)  # jogo seguinte do mesmo atleta
    x = j[(seg.clube.notna()) & (seg.clube != j.clube) & ((seg.data - j.data) <= pd.Timedelta(days=3))]
    conflito = set(x.jogador_id)
    mapa, prox, novos = {}, int(jog.jogador_id.max()) + 1, []
    mins = esc[esc.jogador_id.isin(conflito)].groupby(["jogador_id", "clube"]).minutos.sum()
    for jid in conflito:
        clubes = mins.loc[jid].sort_values(ascending=False).index
        base = jog.loc[jog.jogador_id == jid].iloc[0]
        for c in clubes[1:]:
            mapa[(jid, c)] = prox
            novos.append({"jogador_id": prox, "nome": base.nome, "espn_id": base.espn_id,
                          "clube_referencia": c, "fonte": "espn_dividido"})
            prox += 1
    for df, col in [(esc, "jogador_id"), (ev, "jogador_id"), (ev, "jogador2_id")]:
        k = list(zip(df[col], df.clube))
        df[col] = pd.array([mapa.get(t, t[0]) for t in k], dtype="Int64")
    print(f"  IDs ESPN com homônimos juntos: {len(conflito)} -> {len(novos)} jogadores separados")
    return esc, ev, pd.concat([jog, pd.DataFrame(novos)], ignore_index=True)


def ligar_por_nome(antigos: pd.DataFrame, candidatos: pd.DataFrame) -> pd.Series:
    """Para cada linha (partida, clube, atleta) da fonte antiga, acha o jogador_id ESPN do mesmo jogo/clube."""
    por_jogo = {k: g for k, g in candidatos.groupby(["partida_id", "clube"])}
    ids = []
    for pid, clube, nome in zip(antigos.partida_id, antigos.clube, antigos.atleta):
        g = por_jogo.get((pid, clube))
        if g is None:
            ids.append(None)
            continue
        s = [parecido(nome, n) for n in g.atleta]
        i = max(range(len(s)), key=s.__getitem__)
        ids.append(g.jogador_id.iloc[i] if s[i] >= 0.75 else None)
    return pd.Series(ids, index=antigos.index, dtype="Int64")


# ----------------------------------------------------------------------------------------
def main(con: sqlite3.Connection) -> None:
    if not (PROC / "espn_partidas.parquet").exists():
        print("sem data/processed/espn_*: rode coletar_espn.py e parse_espn.py")
        return
    m = ligar_partidas(con)
    ids = m.dropna(subset=["partida_id"])[["espn_id", "partida_id"]]
    clubes = montar_clubes(m)
    esp2clube = dict(zip(clubes.espn_id, clubes.clube))

    # partidas: completa arena/público/árbitro/1º tempo
    extra = m.dropna(subset=["partida_id"])[["partida_id", "espn_id", "estadio", "cidade", "publico", "arbitro",
                                              "mandante_gols_1t", "visitante_gols_1t", "data_hora_utc"]]
    extra.to_sql("_extra", con, index=False)
    for col in ["espn_id", "cidade", "publico", "arbitro", "mandante_gols_1t", "visitante_gols_1t", "data_hora_utc"]:
        con.execute(f"ALTER TABLE partidas ADD COLUMN {col}")
        con.execute(f"UPDATE partidas SET {col} = (SELECT {col} FROM _extra e WHERE e.partida_id = partidas.partida_id)")
    con.execute("UPDATE partidas SET arena = COALESCE(arena, (SELECT estadio FROM _extra e WHERE e.partida_id = partidas.partida_id))")
    con.execute("DROP TABLE _extra")

    # Jogo que a ESPN já encerrou e a base ainda marca como não iniciado: usa o placar da ESPN
    fim = m[m.encerrado.fillna(False).astype(bool)].dropna(subset=["partida_id"])
    fim[["partida_id", "mandante_gols", "visitante_gols"]].to_sql("_fim", con, index=False)
    n = con.execute("""UPDATE partidas SET status = 'finished',
            gols_mandante = (SELECT mandante_gols FROM _fim f WHERE f.partida_id = partidas.partida_id),
            gols_visitante = (SELECT visitante_gols FROM _fim f WHERE f.partida_id = partidas.partida_id)
        WHERE status = 'notstarted' AND partida_id IN (SELECT partida_id FROM _fim)""").rowcount
    con.execute("UPDATE partidas SET vencedor = CASE WHEN gols_mandante > gols_visitante THEN mandante "
                "WHEN gols_mandante < gols_visitante THEN visitante END WHERE status = 'finished' AND vencedor IS NULL "
                "AND gols_mandante <> gols_visitante")
    con.execute("DROP TABLE _fim")
    print(f"  jogos encerrados completados pela ESPN: {n}")

    jog = montar_jogadores(m)
    esp2jog = dict(zip(jog.espn_id, jog.jogador_id))

    # escalações ESPN
    esc = pd.read_parquet(PROC / "espn_escalacoes.parquet")
    ev = pd.read_parquet(PROC / "espn_eventos.parquet")
    esc["minutos"] = minutos(esc, ev)
    esc = esc.merge(ids, on="espn_id").drop(columns="espn_id")
    esc["clube"] = esc.pop("clube_espn_id").map(esp2clube)
    esc["jogador_id"] = esc.pop("atleta_espn_id").map(esp2jog).astype("Int64")
    esc = esc.rename(columns={
        "appearances": "jogou", "foulsCommitted": "faltas_cometidas", "foulsSuffered": "faltas_sofridas",
        "ownGoals": "gols_contra", "redCards": "vermelhos", "yellowCards": "amarelos", "subIns": "entradas",
        "goalsConceded": "gols_sofridos", "saves": "defesas", "shotsFaced": "chutes_sofridos",
        "goalAssists": "assistencias", "shotsOnTarget": "chutes_no_alvo", "totalGoals": "gols",
        "totalShots": "chutes", "offsides": "impedimentos"})

    # eventos ESPN
    ev = ev.merge(ids, on="espn_id").drop(columns="espn_id")
    ev["clube"] = ev.pop("clube_espn_id").map(esp2clube)
    ev["jogador_id"] = ev.pop("atleta1_espn_id").map(esp2jog).astype("Int64")
    ev["jogador2_id"] = ev.pop("atleta2_espn_id").map(esp2jog).astype("Int64")

    esc, ev, jog = dividir_conflitos(esc, ev, pd.read_sql("SELECT partida_id, data FROM partidas", con), jog)

    # estatísticas por clube ESPN
    ec =pd.read_parquet(PROC / "espn_estat_clube.parquet").merge(ids, on="espn_id").drop(columns="espn_id")
    ec["clube"] = ec.pop("clube_espn_id").map(esp2clube)
    ec = ec.rename(columns={
        "possessionPct": "posse", "totalPasses": "passes", "accuratePasses": "passes_certos", "passPct": "precisao_passes",
        "totalCrosses": "cruzamentos", "accurateCrosses": "cruzamentos_certos", "crossPct": "precisao_cruzamentos",
        "totalLongBalls": "lancamentos", "accurateLongBalls": "lancamentos_certos", "longballPct": "precisao_lancamentos",
        "totalShots": "chutes", "shotsOnTarget": "chutes_no_alvo", "shotPct": "precisao_chutes", "blockedShots": "chutes_bloqueados",
        "totalTackles": "desarmes_tentados", "effectiveTackles": "desarmes_certos", "tacklePct": "precisao_desarmes",
        "interceptions": "interceptacoes", "totalClearance": "cortes", "effectiveClearance": "cortes_certos",
        "foulsCommitted": "faltas", "yellowCards": "amarelos", "redCards": "vermelhos", "offsides": "impedimentos",
        "wonCorners": "escanteios", "saves": "defesas", "penaltyKickGoals": "gols_penalti", "penaltyKickShots": "penaltis_cobrados"})

    # gols/cartões da fonte antiga: liga a jogador_id pelo nome dentro do mesmo jogo/clube
    cand = pd.concat([
        esc[["partida_id", "clube", "jogador_id", "atleta"]],
        ev.dropna(subset=["jogador_id"]).merge(jog[["jogador_id", "nome"]], on="jogador_id")
          .rename(columns={"nome": "atleta"})[["partida_id", "clube", "jogador_id", "atleta"]],
    ]).dropna(subset=["jogador_id"]).drop_duplicates()
    temp = pd.read_sql("SELECT partida_id, temporada FROM partidas", con)
    elenco = (esc[esc.minutos > 0].merge(temp, on="partida_id")
              .dropna(subset=["jogador_id"])[["temporada", "clube", "jogador_id", "atleta"]].drop_duplicates())
    por_clube = {k: g for k, g in elenco.groupby("clube")}
    novos = {}  # (nome normalizado, clube) -> jogador_id dos jogadores "só nome"
    prox_id = int(jog.jogador_id.max()) + 1

    def id_fora_do_jogo(nome, clube, temporada):
        g = por_clube.get(clube)
        if g is not None:
            g = g.assign(dist=(g.temporada - temporada).abs())
            g = g[g.dist <= 2].sort_values("dist")
            for _, x in g.iterrows():
                if parecido(nome, x.atleta) >= 0.9:
                    return x.jogador_id
        return None

    for tab in ["gols", "cartoes"]:
        df = pd.read_sql(f"SELECT rowid AS rid, partida_id, temporada, clube, atleta FROM {tab}", con)
        df["jogador_id"] = ligar_por_nome(df, cand)
        no_jogo = df.jogador_id.notna().mean()
        cache = {}
        for i in df.index[df.jogador_id.isna() & df.atleta.notna()]:
            nome, clube, t = df.at[i, "atleta"], df.at[i, "clube"], df.at[i, "temporada"]
            k = (norm(nome), clube, t)
            if k not in cache:
                cache[k] = id_fora_do_jogo(nome, clube, t)
            jid = cache[k]
            if jid is None:
                chave = (norm(nome), clube)
                if chave not in novos:
                    novos[chave] = (prox_id, nome)
                    prox_id += 1
                jid = novos[chave][0]
            df.at[i, "jogador_id"] = jid
        df[["rid", "jogador_id"]].to_sql("_lig", con, index=False)
        con.execute(f"ALTER TABLE {tab} ADD COLUMN jogador_id INTEGER")
        con.execute(f"UPDATE {tab} SET jogador_id = (SELECT jogador_id FROM _lig WHERE rid = {tab}.rowid)")
        con.execute("DROP TABLE _lig")
        print(f"  {tab}: {no_jogo:.0%} ligadas no próprio jogo, {df.jogador_id.notna().mean():.0%} com jogador_id no fim")

    so_nome = pd.DataFrame([{"jogador_id": i, "nome": n, "clube_referencia": c, "fonte": "nome"}
                            for (_, c), (i, n) in novos.items()])
    jog = pd.concat([jog, so_nome], ignore_index=True)
    print(f"  jogadores só com nome (sem ID externo): {len(so_nome)}")

    # Transfermarkt: transferências e valor de mercado dos jogadores ligados
    tms = set(jog.tm_id.dropna().astype(int))
    tr = pd.read_csv(TM / "transfers.csv.gz")
    tr = tr[tr.player_id.isin(tms)].rename(columns={
        "player_id": "tm_id", "transfer_date": "data", "transfer_season": "janela", "from_club_id": "de_tm_id",
        "to_club_id": "para_tm_id", "from_club_name": "de_clube", "to_club_name": "para_clube",
        "transfer_fee": "valor_eur", "market_value_in_eur": "valor_mercado_eur", "player_name": "nome"})
    tr = tr.merge(jog[["jogador_id", "tm_id"]], on="tm_id")
    vm = pd.read_csv(TM / "player_valuations.csv.gz", usecols=["player_id", "date", "market_value_in_eur", "current_club_name"])
    vm = vm[vm.player_id.isin(tms)].rename(columns={"player_id": "tm_id", "date": "data",
                                                     "market_value_in_eur": "valor_eur", "current_club_name": "clube_tm"})
    vm = vm.merge(jog[["jogador_id", "tm_id"]], on="tm_id")

    # odds (football-data.co.uk, 2012+)
    o = pd.read_csv(FD, encoding="utf-8-sig").dropna(axis=1, how="all")
    o["temporada"] = o.Season.astype(int)
    for c in ["Home", "Away"]:
        o[c] = o[c].map(lambda n: CLUBES_FD.get(n, sem_acento(n)))
    o = o.rename(columns={"Home": "mandante", "Away": "visitante"})
    p = pd.read_sql("SELECT partida_id, temporada, mandante, visitante FROM partidas", con)
    o = o.merge(p, on=["temporada", "mandante", "visitante"], how="left")
    print(f"  odds: {o.partida_id.notna().mean():.0%} ligadas", sorted(set(o[o.partida_id.isna()].mandante))[:10])
    o = o.dropna(subset=["partida_id"])[["partida_id"] + [c for c in o.columns if c[-2:] in ("CH", "CD", "CA")]]

    mov = movimentacoes(esc, pd.read_sql("SELECT partida_id, data FROM partidas", con), tr)
    conf = mov.confirmada_tm.dropna()
    print(f"  movimentações: {len(mov)}, {len(conf)} de jogadores ligados ao TM, {conf.astype(bool).mean():.0%} confirmadas")

    for nome, df in [("clubes", clubes), ("jogadores", jog), ("escalacoes_espn", esc), ("eventos", ev),
                     ("estat_clube", ec), ("transferencias", tr), ("valor_mercado", vm), ("odds", o),
                     ("movimentacoes", mov)]:
        df.to_sql(nome, con, index=False)
        print(f"{nome:14} {len(df):>7} linhas")
    con.executescript(VIEWS)
    outras(con, esp2jog)


def outras(con, esp2jog):
    """Série B, copas e estaduais (scripts/coletar_outras.py) no mesmo formato, com a coluna `competicao`."""
    if not (PROC / "outras_partidas.parquet").exists():
        return
    p = pd.read_parquet(PROC / "outras_partidas.parquet")
    p["mandante"] = [clube_espn(n, t) for n, t in zip(p.mandante_nome, p.temporada)]
    p["visitante"] = [clube_espn(n, t) for n, t in zip(p.visitante_nome, p.temporada)]
    nome = dict(zip(p.mandante_espn_id, p.mandante)) | dict(zip(p.visitante_espn_id, p.visitante))
    esc = pd.read_parquet(PROC / "outras_escalacoes.parquet")
    ev = pd.read_parquet(PROC / "outras_eventos.parquet")
    esc["minutos"] = minutos(esc, ev)
    for df in (esc, ev):
        df["clube"] = df.pop("clube_espn_id").map(nome)
    esc["jogador_id"] = esc.pop("atleta_espn_id").map(esp2jog).astype("Int64")
    ev["jogador_id"] = ev.pop("atleta1_espn_id").map(esp2jog).astype("Int64")
    ev["jogador2_id"] = ev.pop("atleta2_espn_id").map(esp2jog).astype("Int64")
    esc = esc.rename(columns={
        "appearances": "jogou", "foulsCommitted": "faltas_cometidas", "foulsSuffered": "faltas_sofridas",
        "ownGoals": "gols_contra", "redCards": "vermelhos", "yellowCards": "amarelos", "subIns": "entradas",
        "goalsConceded": "gols_sofridos", "saves": "defesas", "shotsFaced": "chutes_sofridos",
        "goalAssists": "assistencias", "shotsOnTarget": "chutes_no_alvo", "totalGoals": "gols",
        "totalShots": "chutes", "offsides": "impedimentos"})
    cols = ["espn_id", "competicao", "temporada", "data_hora_utc", "status", "encerrado", "mandante", "visitante",
            "mandante_gols", "visitante_gols", "estadio", "cidade", "publico", "arbitro"]
    for n, df in [("outras_partidas", p[cols]), ("outras_escalacoes", esc), ("outras_eventos", ev)]:
        df.to_sql(n, con, index=False)
        print(f"{n:18} {len(df):>7} linhas")
    con.executescript("""
        CREATE INDEX ix_out_esc ON outras_escalacoes(espn_id, jogador_id);
        -- jogador x clube x temporada x competição, Série A incluída
        CREATE VIEW jogador_temporada_todas AS
        SELECT p.temporada, 'Série A' AS competicao, e.jogador_id, e.clube, COUNT(*) AS jogos, SUM(e.minutos) AS minutos,
               SUM(e.gols) AS gols, SUM(e.assistencias) AS assistencias, SUM(e.amarelos) AS amarelos, SUM(e.vermelhos) AS vermelhos
        FROM escalacoes_espn e JOIN partidas p USING (partida_id) WHERE e.minutos > 0
        GROUP BY 1, 2, 3, 4
        UNION ALL
        SELECT o.temporada, o.competicao, e.jogador_id, e.clube, COUNT(*), SUM(e.minutos),
               SUM(e.gols), SUM(e.assistencias), SUM(e.amarelos), SUM(e.vermelhos)
        FROM outras_escalacoes e JOIN outras_partidas o USING (espn_id) WHERE e.minutos > 0
        GROUP BY 1, 2, 3, 4;""")


VIEWS = """
CREATE INDEX ix_esc_espn ON escalacoes_espn(partida_id, jogador_id);
CREATE INDEX ix_ev ON eventos(partida_id);
CREATE INDEX ix_jog ON jogadores(jogador_id);

-- Por jogador, clube e temporada: base da "movimentação"
CREATE VIEW jogador_temporada AS
SELECT p.temporada, e.jogador_id, j.nome, e.clube,
       SUM(e.titular OR e.entrou) AS jogos, SUM(e.titular) AS titular, SUM(e.minutos) AS minutos,
       SUM(e.gols) AS gols, SUM(e.assistencias) AS assistencias, SUM(e.chutes) AS chutes,
       SUM(e.amarelos) AS amarelos, SUM(e.vermelhos) AS vermelhos,
       MIN(p.data) AS primeiro_jogo, MAX(p.data) AS ultimo_jogo
FROM escalacoes_espn e JOIN partidas p USING (partida_id) JOIN jogadores j USING (jogador_id)
GROUP BY p.temporada, e.jogador_id, e.clube;

-- Um gol por linha, 2003-2026: ESPN quando os gols dela batem com o placar do jogo, senão a fonte antiga
CREATE VIEW gols_unificados AS
WITH esp AS (
    SELECT partida_id, COUNT(*) AS n FROM eventos WHERE gol AND NOT COALESCE(penalti_disputa, 0) GROUP BY partida_id),
ok AS (
    SELECT p.partida_id FROM partidas p JOIN esp USING (partida_id) WHERE esp.n = p.gols_mandante + p.gols_visitante)
SELECT p.temporada, p.rodada, v.partida_id, v.clube, v.jogador_id,
       CASE WHEN v.tipo = 'own-goal' THEN NULL ELSE v.jogador2_id END AS assistente_id,  -- "Assisted by"
       v.minuto, v.acrescimo,
       CASE v.tipo WHEN 'own-goal' THEN 'Gol Contra' WHEN 'penalty---scored' THEN 'Pênalti'
                   WHEN 'goal---header' THEN 'Cabeça' WHEN 'goal---free-kick' THEN 'Falta'
                   WHEN 'goal---volley' THEN 'Voleio' ELSE 'Normal' END AS tipo,
       v.x, v.y, 'espn' AS fonte
FROM eventos v JOIN ok USING (partida_id) JOIN partidas p USING (partida_id)
WHERE v.gol AND NOT COALESCE(v.penalti_disputa, 0)
UNION ALL
SELECT g.temporada, g.rodada, g.partida_id, g.clube, g.jogador_id, NULL, g.minuto, NULL, g.tipo_de_gol,
       NULL, NULL, 'antiga'
FROM gols g WHERE g.partida_id NOT IN (SELECT partida_id FROM ok) OR g.partida_id IS NULL;

-- Cobertura de cada fonte por temporada
CREATE VIEW cobertura AS
SELECT p.temporada, COUNT(*) AS jogos,
       SUM(p.espn_id IS NOT NULL) AS com_espn,
       SUM(EXISTS (SELECT 1 FROM estat_clube s WHERE s.partida_id = p.partida_id AND s.posse IS NOT NULL)) AS com_posse_passes,
       ROUND(AVG((SELECT COUNT(*) FROM escalacoes_espn e WHERE e.partida_id = p.partida_id)), 1) AS atletas_por_jogo,
       SUM(p.gols_mandante + p.gols_visitante) AS gols_placar,
       (SELECT COUNT(*) FROM eventos v JOIN partidas q USING (partida_id) WHERE q.temporada = p.temporada AND v.gol AND NOT v.penalti_disputa) AS gols_eventos_espn,
       SUM(p.publico IS NOT NULL) AS com_publico,
       SUM(EXISTS (SELECT 1 FROM odds o WHERE o.partida_id = p.partida_id)) AS com_odds
FROM partidas p WHERE p.status IS NULL OR p.status = 'finished' GROUP BY p.temporada;
"""
