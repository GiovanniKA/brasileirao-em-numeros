"""Exporta os dados do painel (dashboard) em CSVs pequenos: data/processed/painel/*.csv

Rode depois de elo.py, simular.py, jogadores.py e prever.py (scripts/atualizar.py faz a ordem).
"""
import json
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "painel"
FOCO = ["Palmeiras", "Flamengo", "Corinthians"]


def simulacao_mao(con):
    """O que o painel precisa para rodar o modelo no navegador (simulação à mão): jogos que faltam, tabela atual com o
    Elo de cada clube e os parâmetros do Elo v2 (mesma conta de scripts/simular.py)."""
    import json
    from rebaixado import PENALIDADE
    from elo import MAXG
    m = json.loads((ROOT / "data" / "processed" / "modelo2.json").read_text())
    pd.read_sql("SELECT * FROM sim_jogos", con).to_csv(OUT / "sim_jogos.csv", index=False)
    t = pd.read_sql("SELECT clube, pontos, vitorias, saldo, gols_pro, jogos FROM classificacao WHERE temporada = (SELECT MAX(temporada) FROM simulacao)", con)
    t.assign(elo=t.clube.map(m["ratings"]).round(1)).to_csv(OUT / "sim_tab.csv", index=False)
    par = dict(m["placar"], mando=m["mando"], K=m["K"], penalidade=PENALIDADE, maxg=MAXG)
    pd.DataFrame({"chave": list(par), "valor": list(par.values())}).to_csv(OUT / "sim_param.csv", index=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(os.environ.get("BRASILEIRAO_DB", ROOT / "data" / "brasileirao.db"))

    s = pd.read_sql("""SELECT s.clube, c.posicao, s.pontos_hoje, c.jogos, s.jogos_restantes, s.pontos_medio,
                              s.pontos_p5, s.pontos_p95, s.pos_p5, s.pos_p95, s.titulo, s.top4, s.top5, s.top6, s.rebaixamento,
                              s.lib_direta, s.lib_pre, s.lib_total
                       FROM simulacao s JOIN classificacao c ON c.clube = s.clube AND c.temporada = s.temporada
                       ORDER BY c.posicao""", con)
    for c in ["titulo", "top4", "top5", "top6", "rebaixamento", "lib_direta", "lib_pre", "lib_total"]:
        s[c] = (100 * s[c]).round(1)  # em %
    s.to_csv(OUT / "simulacao.csv", index=False)
    pd.read_sql("SELECT * FROM simulacao_finais", con).to_csv(OUT / "finais.csv", index=False)
    pd.read_sql("SELECT ate_posicao, ROUND(100 * prob, 1) AS prob FROM simulacao_corte", con).to_csv(OUT / "zona_libertadores.csv", index=False)
    pd.read_sql("SELECT * FROM simulacao_meta", con).to_csv(OUT / "meta.csv", index=False)
    simulacao_mao(con)

    p = pd.read_sql("SELECT * FROM previsoes", con)
    p = p[~p.data_hora_utc.str.startswith("2026-02")]  # adiados (sem data nova) ficam de fora
    for c in ["p_casa", "p_empate", "p_fora", "mkt_casa", "mkt_empate", "mkt_fora"]:
        p[c] = (100 * p[c]).round(1)
    p["jogo"] = p.mandante + " × " + p.visitante
    p[["espn_id", "data_hora_utc", "jogo", "mandante", "visitante", "fonte", "p_casa", "p_empate", "p_fora",
       "mkt_casa", "mkt_empate", "mkt_fora"]].sort_values("data_hora_utc").to_csv(OUT / "previsoes.csv", index=False)

    # Elo v2 (todas as competições) quando existir; senão o Elo da Série A
    tem_v2 = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name = 'elo2'").fetchone()[0]
    e = pd.read_sql("""SELECT substr(data, 1, 10) AS data, mandante, visitante, elo_mandante, elo_visitante FROM elo2 WHERE temporada >= 2006"""
                    if tem_v2 else """SELECT p.data, l.mandante, l.visitante, l.elo_mandante, l.elo_visitante
                       FROM elo l JOIN partidas p USING (partida_id) WHERE l.temporada >= 2006""", con)
    longa = pd.concat([e[["data", "mandante", "elo_mandante"]].set_axis(["data", "clube", "elo"], axis=1),
                       e[["data", "visitante", "elo_visitante"]].set_axis(["data", "clube", "elo"], axis=1)])
    longa = longa[longa.clube.isin(FOCO)]
    longa["mes"] = longa.data.str[:7]
    m = longa.sort_values("data").groupby(["clube", "mes"]).elo.last().round(0).reset_index()
    m["data"] = m.mes + "-01"
    m[["clube", "data", "elo"]].to_csv(OUT / "elo_foco.csv", index=False)

    j = json.loads((ROOT / "data" / "processed" / "jogadores_painel.json").read_text())
    por90, elenco, contr = [], [], []
    for c in FOCO:
        d = j["clubes"][c]
        por90 += [dict(clube=c, **r) for r in d["por90"][:10]]
        elenco += [dict(clube=c, **r) for r in d["elenco_2026"]]
        contr += [dict(clube=c, **r) for r in d["contratacoes"]]
    pd.DataFrame(por90).assign(ga90=lambda x: x.ga90.round(2)).to_csv(OUT / "jogadores_ga90.csv", index=False)
    pd.DataFrame(elenco).astype({"minutos": int, "gols": int, "assist": int}).to_csv(OUT / "elenco_2026.csv", index=False)
    c = pd.DataFrame(contr)
    c = c.assign(ga90_antes=c.ga90_antes.round(2), ga90_depois=c.ga90_depois.round(2),
                 uso_depois=(100 * c.uso_depois).round(0), valor_mi_eur=c.valor_mi_eur.round(1))
    c[["clube", "nome", "posicao", "de", "chegada", "valor_mi_eur", "ga90_antes", "ga90_depois", "uso_depois", "jogos_depois"]] \
        .sort_values(["clube", "chegada"], ascending=[True, False]).to_csv(OUT / "contratacoes.csv", index=False)
    extras(con)
    for f in sorted(OUT.glob("*.csv")):
        print(f"{f.name:22} {sum(1 for _ in f.open()) - 1:>5} linhas  {f.stat().st_size // 1024} KB")



def serie_b(con) -> pd.DataFrame:
    """Posição final de cada clube na Série B (2008 em diante), calculada dos jogos: pontos, vitórias, saldo, gols pró."""
    j = pd.read_sql("""SELECT temporada, mandante, visitante, mandante_gols AS gm, visitante_gols AS gv FROM outras_partidas
                       WHERE competicao = 'Série B' AND mandante_gols IS NOT NULL AND mandante <> 'TBD Home'""", con)
    lados = pd.concat([
        j.assign(clube=j.mandante, gp=j.gm, gc=j.gv), j.assign(clube=j.visitante, gp=j.gv, gc=j.gm)])
    lados["pts"] = (lados.gp > lados.gc) * 3 + (lados.gp == lados.gc)
    t = lados.groupby(["temporada", "clube"]).agg(jogos=("pts", "size"), pontos=("pts", "sum"), vitorias=("pts", lambda s: (s == 3).sum()),
                                                  gols_pro=("gp", "sum"), gols_contra=("gc", "sum")).reset_index()
    t["saldo"] = t.gols_pro - t.gols_contra
    t = t.sort_values(["temporada", "pontos", "vitorias", "saldo", "gols_pro"], ascending=[True, False, False, False, False])
    t["posicao"] = t.groupby("temporada").cumcount() + 1
    return t[["temporada", "clube", "posicao", "pontos", "jogos"]].astype({"pontos": int, "jogos": int})


# Épocas: cortes escolhidos pelos dados (scripts/epocas.py e o teste de segmentação no relatório):
# resultados (gols, mando, empates, desequilíbrio, campeão) mudam em 2010; estilo (passes, precisão,
# cruzamentos, lançamentos, desarmes, faltas por jogo, ESPN desde 2014) muda em 2017 e 2022.
EPOCAS = [("2003–2009", 2003, 2009), ("2010–2016", 2010, 2016), ("2017–2021", 2017, 2021), ("2022–2026", 2022, 2026)]
VAGAS = {"4-2-3-1": {"Goleiro": 1, "Zagueiro": 2, "Lateral": 2, "Volante": 2, "Meia": 3, "Atacante": 1},
         "4-3-3": {"Goleiro": 1, "Zagueiro": 2, "Lateral": 2, "Volante": 1, "Meia": 2, "Atacante": 3},
         "4-1-4-1": {"Goleiro": 1, "Zagueiro": 2, "Lateral": 2, "Volante": 1, "Meia": 4, "Atacante": 1},
         "4-4-2": {"Goleiro": 1, "Zagueiro": 2, "Lateral": 2, "Volante": 2, "Meia": 2, "Atacante": 2}}


def epocas_painel(con, c: pd.DataFrame) -> None:
    era = lambda a: next(n for n, i, f in EPOCAS if i <= a <= f)
    # estilo de jogo por temporada (ESPN, por time e por jogo)
    st = pd.read_sql("""SELECT p.temporada, AVG(e.passes) AS passes, 100 * AVG(e.precisao_passes) AS precisao_passes, AVG(e.cruzamentos) AS cruzamentos,
                               AVG(e.lancamentos) AS lancamentos, AVG(e.desarmes_tentados) AS desarmes, AVG(e.faltas) AS faltas, AVG(e.chutes) AS chutes
                        FROM estat_clube e JOIN partidas p USING (partida_id) WHERE e.passes > 0 AND p.temporada >= 2014 GROUP BY 1""", con).round(1)
    st.to_csv(OUT / "estilo.csv", index=False)
    # clubes que marcaram cada época: títulos, aproveitamento médio e G4
    c = c.assign(epoca=c.temporada.map(era))
    cl = c.groupby(["epoca", "clube"]).agg(temporadas=("temporada", "size"), titulos=("posicao", lambda p: int((p == 1).sum())),
                                           g4=("posicao", lambda p: int((p <= 4).sum())), aproveitamento=("aproveitamento", "mean")).reset_index()
    cl = cl[cl.temporadas >= 3].sort_values(["epoca", "titulos", "aproveitamento"], ascending=[True, False, False])
    cl["rank"] = cl.groupby("epoca").cumcount() + 1
    cl[cl["rank"] <= 6].round(1).to_csv(OUT / "epocas_clubes.csv", index=False)
    # formação mais usada (ESPN, desde 2015) e seleção pelo índice (desde 2008)
    f = pd.read_sql("""SELECT temporada, formacao_mandante AS f FROM partidas WHERE formacao_mandante <> '' AND temporada >= 2015
                       UNION ALL SELECT temporada, formacao_visitante FROM partidas WHERE formacao_visitante <> '' AND temporada >= 2015""", con)
    f["epoca"] = f.temporada.map(era)
    form = f.groupby("epoca").f.agg(lambda s: s.value_counts().index[0]).to_dict()
    fr = f.groupby("epoca").f.agg(lambda s: round(100 * s.value_counts(normalize=True).iloc[0])).to_dict()
    ij = pd.read_sql("SELECT nome, clube, temporada, funcao, min, indice FROM indice_jogador", con)
    ij["epoca"] = ij.temporada.map(era)
    linhas = []
    for nome, i, fim in EPOCAS:
        fm = form.get(nome, "4-4-2") if form.get(nome) in VAGAS else "4-2-3-1" if nome in form else "4-4-2"
        d = ij[ij.epoca == nome]
        car = d.groupby(["nome", "funcao"]).apply(lambda g: pd.Series({
            "indice": np.average(g.indice, weights=g["min"]), "temporadas": len(g), "minutos": g["min"].sum(),
            "clube": g.groupby("clube")["min"].sum().idxmax(), "anos": f"{g.temporada.min()}–{g.temporada.max()}"}), include_groups=False).reset_index()
        car = car[car.temporadas >= min(3, fim - max(i, 2008) + 1)]
        usados = set()
        for papel, k in VAGAS[fm].items():
            # sem jogadores do papel (códigos genéricos da ESPN nos anos antigos): usa o papel vizinho
            pool = car[(car.funcao == papel) & ~car.nome.isin(usados)]
            if len(pool) < k:
                pool = pd.concat([pool, car[(car.funcao == {"Lateral": "Zagueiro", "Meia": "Volante", "Volante": "Meia"}.get(papel, papel)) & ~car.nome.isin(usados)]])
            for r in pool.drop_duplicates("nome").nlargest(k, "indice").itertuples():
                usados.add(r.nome)
                linhas.append({"epoca": nome, "formacao": fm, "formacao_pct": fr.get(nome), "funcao": papel, "nome": r.nome, "clube": r.clube,
                               "indice": round(r.indice), "temporadas": r.temporadas, "anos": r.anos})
    pd.DataFrame(linhas).to_csv(OUT / "epocas_selecao.csv", index=False)


def extras(con) -> None:
    """Dados das abas Times, Temporadas, Jogadores, Épocas e Modelo do painel."""
    import numpy as np
    from cores import cor
    from historias import gols_com_contexto

    # temporadas: tabela final de todos os anos
    c = pd.read_sql("""SELECT temporada, posicao, clube, jogos, pontos, vitorias, empates, derrotas, gols_pro, gols_contra, saldo, aproveitamento
                       FROM classificacao ORDER BY temporada, posicao""", con)
    c.to_csv(OUT / "classificacao_hist.csv", index=False)
    serie_b(con).to_csv(OUT / "serie_b.csv", index=False)
    epocas_painel(con, c)
    # cores dos clubes (para a página)
    pd.DataFrame({"clube": sorted(c.clube.unique())}).assign(cor=lambda d: d.clube.map(cor)).to_csv(OUT / "cores.csv", index=False)

    # medidas por temporada (épocas)
    t = pd.read_sql("""SELECT temporada, ROUND(AVG(gols_mandante + gols_visitante), 3) AS gols_por_jogo,
                              ROUND(100.0 * AVG(gols_mandante > gols_visitante), 1) AS vitoria_casa,
                              ROUND(100.0 * AVG(gols_mandante = gols_visitante), 1) AS empates
                       FROM partidas WHERE status IS NULL OR status = 'finished' GROUP BY temporada""", con)
    eq = c.groupby("temporada").aproveitamento.std().round(1).rename("desequilibrio")
    camp = c[c.posicao == 1].set_index("temporada")[["clube", "pontos", "aproveitamento"]].rename(
        columns={"clube": "campeao", "pontos": "pontos_campeao", "aproveitamento": "aprov_campeao"})
    g = pd.read_sql("""SELECT g.temporada, j.nome, g.clube, COUNT(*) AS gols FROM gols_unificados g JOIN jogadores j USING (jogador_id)
                       WHERE g.tipo <> 'Gol Contra' GROUP BY 1, 2, 3""", con)
    art = g.sort_values("gols", ascending=False).drop_duplicates("temporada").set_index("temporada")[["nome", "clube", "gols"]] \
        .rename(columns={"nome": "artilheiro", "clube": "clube_artilheiro", "gols": "gols_artilheiro"})
    t = t.set_index("temporada").join(eq).join(camp).join(art).reset_index()
    t["epoca"] = t.temporada.map(lambda a: next(n for n, i, f in EPOCAS if i <= a <= f))
    t.to_csv(OUT / "temporadas.csv", index=False)

    # artilheiros por clube e temporada (5+ gols, ou top 3 do clube no ano)
    g = g.sort_values(["temporada", "clube", "gols"], ascending=[True, True, False])
    g["rank"] = g.groupby(["temporada", "clube"]).gols.rank(method="first", ascending=False)
    g[(g.gols >= 5) | (g["rank"] <= 3)].drop(columns="rank").to_csv(OUT / "artilheiros.csv", index=False)

    # Elo v2 mensal de todos os clubes que jogaram a Série A
    e = pd.read_sql("SELECT substr(data, 1, 7) AS mes, mandante, visitante, elo_mandante, elo_visitante FROM elo2 WHERE temporada >= 2006", con)
    longa = pd.concat([e[["mes", "mandante", "elo_mandante"]].set_axis(["mes", "clube", "elo"], axis=1),
                       e[["mes", "visitante", "elo_visitante"]].set_axis(["mes", "clube", "elo"], axis=1)])
    longa = longa[longa.clube.isin(set(c.clube))]
    m = longa.groupby(["clube", "mes"]).elo.last().round(0).reset_index()
    m["data"] = m.mes + "-01"
    m[["clube", "data", "elo"]].to_csv(OUT / "elo_mensal.csv", index=False)

    # índice de jogadores por temporada (2016-2026)
    ij = pd.read_sql("""SELECT nome, temporada, clube, funcao, grupo, min AS minutos, indice, g AS gols, a AS assistencias, pg AS pontos_gerados, part,
                              ROUND(impacto, 2) AS impacto, ROUND(defesa_rel, 2) AS defesa_rel, ROUND(100 * uso) AS uso, alertas FROM indice_jogador""", con)
    ij["indice"] = ij.indice.round(0)
    ij["participacao"] = (100 * ij.pop("part")).round(0)
    ij.to_csv(OUT / "indice_jogadores.csv", index=False)

    # pontos gerados, decisivos e duplas
    G = gols_com_contexto(con)
    nomes = pd.read_sql("SELECT jogador_id, nome FROM jogadores", con).set_index("jogador_id").nome
    G = G[G.proprio]
    G["nome"] = G.jogador_id.map(nomes)
    G["decisivo_fim"] = (G.minuto >= 80) & (G.pontos_gerados > 0)
    pg = G.groupby(["jogador_id", "clube"]).agg(nome=("nome", "first"), gols=("partida_id", "size"), pontos=("pontos_gerados", "sum"),
                                                decisivos_fim=("decisivo_fim", "sum"), de=("temporada", "min"), ate=("temporada", "max")).reset_index()
    pg[pg.gols >= 8].drop(columns="jogador_id").sort_values("pontos", ascending=False).to_csv(OUT / "pontos_gerados.csv", index=False)
    d = G[G.jogador2_id.notna() & (G.temporada >= 2014)]
    du = d.groupby(["jogador2_id", "jogador_id", "clube"]).agg(gols=("partida_id", "size"), pontos=("pontos_gerados", "sum")).reset_index()
    du["garcom"], du["artilheiro"] = du.jogador2_id.map(nomes), du.jogador_id.map(nomes)
    du = du[du.gols >= 3].sort_values("gols", ascending=False)
    du["dupla"] = du.garcom + " → " + du.artilheiro
    du[["dupla", "garcom", "artilheiro", "clube", "gols", "pontos"]].drop_duplicates("dupla").to_csv(OUT / "duplas.csv", index=False)

    # dificuldade dos jogos de 2026 (todos os clubes)
    df = pd.read_sql("""SELECT d.clube, d.data, d.rodada, d.adversario, d.em_casa, d.encerrado, d.dificuldade, d.parte_rival_e_mando,
                               d.parte_escalacao, d.parte_desgaste, d.pontos FROM dificuldade d WHERE d.temporada = 2026""", con)
    df["local"] = np.where(df.pop("em_casa") == 1, "casa", "fora")
    df["jogo"] = df.clube + " × " + df.adversario + " (" + df.data + ")"
    df.round(1).to_csv(OUT / "dificuldade_2026.csv", index=False)

    # validação dos modelos (régua comum: log loss 2016-2025)
    pd.DataFrame([
        {"modelo": "Taxas históricas (casa/empate/fora)", "log_loss": 1.0544, "grupo": "referência"},
        {"modelo": "Elo original (só Série A)", "log_loss": 1.0206, "grupo": "Elo"},
        {"modelo": "Elo v2 (todas as competições, bayesiano)", "log_loss": 1.0193, "grupo": "Elo"},
        {"modelo": "Elo v2 + escalação provável", "log_loss": 1.0193, "grupo": "Elo + informação do jogo"},
        {"modelo": "Elo v2 + escalação real (~1h antes)", "log_loss": 1.0174, "grupo": "Elo + informação do jogo"},
        {"modelo": "Modelo complexo (gradient boosting)", "log_loss": 1.0268, "grupo": "complexo"},
        {"modelo": "Mercado (odds de fechamento)", "log_loss": 0.9980, "grupo": "referência"},
    ]).to_csv(OUT / "validacao.csv", index=False)


if __name__ == "__main__":
    main()
