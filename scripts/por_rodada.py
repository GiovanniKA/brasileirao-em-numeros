"""A temporada rodada a rodada: a tabela de cada momento e as chances que o modelo dava ali.

Para cada rodada r (0 = antes da 1ª, até a última), o corte é a data da rodada (mediana dos jogos dela) mais dois dias:
- datas: no horário de Brasília (a fonte dá o dia em UTC desde 2024, e jogo de fim de noite cairia no dia seguinte);
- tabela: só os jogos já disputados antes do corte (jogo adiado entra quando foi jogado de verdade);
- força de cada clube: o Elo v2 de antes do primeiro jogo depois do corte (o que o modelo sabia naquele dia);
- chances: 10.000 simulações do resto do campeonato com a mesma conta de scripts/simular.py (placar pelo Elo,
  Elo atualizado jogo a jogo, penalidade de quem já caiu, desempate por vitórias, saldo e gols pró).

Limites: os parâmetros da camada de placar são os de hoje (ajustados com dados até o fim do ano, mas mudam pouco);
a Libertadores aparece como zona até o 6º (g6): a vaga real dependeu das finais das copas, que ainda não
tinham acontecido.

    .venv/bin/python scripts/por_rodada.py [temporada]  ->  data/processed/painel/por_rodada.csv
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elo import MAXG, matriz_placar, mult_margem  # noqa: E402
from rebaixado import PENALIDADE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
N = 10_000
# jogo remarcado tem a data nova em `data` e a hora antiga em data_hora_utc: vale a data
JOGOS = """SELECT rodada, CASE WHEN substr(data_hora_utc, 1, 10) = data THEN date(data_hora_utc, '-3 hours') ELSE data END data,
                  mandante, visitante, gols_mandante gm, gols_visitante gv, status
           FROM partidas WHERE temporada = ? ORDER BY 2, data_hora_utc"""


def tabela(clubes, feitos):
    t = pd.DataFrame(0, index=clubes, columns=["pts", "j", "v", "e", "d", "gp", "gc"])
    for m, v, gm, gv in feitos[["mandante", "visitante", "gm", "gv"]].itertuples(index=False):
        for c, a, b in ((m, gm, gv), (v, gv, gm)):
            t.loc[c, ["j", "gp", "gc"]] += [1, a, b]
            t.loc[c, "v" if a > b else "e" if a == b else "d"] += 1
    t["pts"] = 3 * t.v + t.e
    t["saldo"] = t.gp - t.gc
    t = t.sort_values(["pts", "v", "saldo", "gp"], ascending=False)
    t["pos"] = range(1, len(t) + 1)
    return t


def simular(t, resto, R, m, rng):
    clubes = list(t.index); ix = {c: i for i, c in enumerate(clubes)}; n = len(clubes)
    pts = np.tile(t.pts.values, (N, 1)).astype(float); vit = np.tile(t.v.values, (N, 1)).astype(float)
    sal = np.tile(t.saldo.values, (N, 1)).astype(float); gp = np.tile(t.gp.values, (N, 1)).astype(float)
    Rt = np.tile([R[c] for c in clubes], (N, 1)).astype(float)
    resta = np.array([38 - t.j[c] for c in clubes], float)
    p, K, H = m["placar"], m["K"], m["mando"]
    margem = np.array([mult_margem(d) for d in range(2 * MAXG + 1)])
    caiu = lambda c: (pts > (pts[:, c] + 3 * resta[c])[:, None]).sum(1) >= n - 3
    for a, b in zip(resto.mandante.map(ix), resto.visitante.map(ix)):
        x = (Rt[:, a] + H - Rt[:, b] - PENALIDADE * caiu(a) + PENALIDADE * caiu(b)) / 400
        P = matriz_placar(np.exp(p["a_m"] + p["b_m"] * x), np.exp(p["a_v"] + p["b_v"] * x), p["theta"]).reshape(N, -1)
        k = (P.cumsum(1) < rng.random((N, 1))).sum(1).clip(max=P.shape[1] - 1)
        gm, gv = k // (MAXG + 1), k % (MAXG + 1)
        s = np.where(gm > gv, 1.0, np.where(gm == gv, 0.5, 0.0))
        pts[:, a] += np.where(gm > gv, 3, gm == gv); pts[:, b] += np.where(gv > gm, 3, gm == gv)
        vit[:, a] += gm > gv; vit[:, b] += gv > gm; sal[:, a] += gm - gv; sal[:, b] += gv - gm; gp[:, a] += gm; gp[:, b] += gv
        e = 1 / (1 + 10 ** (-(Rt[:, a] + H - Rt[:, b]) / 400)); d = K * margem[np.abs(gm - gv)] * (s - e)
        Rt[:, a] += d; Rt[:, b] -= d; resta[a] -= 1; resta[b] -= 1
    pos = (-(pts * 1e9 + vit * 1e6 + (sal + 500) * 1e3 + gp)).argsort(1).argsort(1) + 1
    return pd.DataFrame({"titulo": (pos == 1).mean(0), "g4": (pos <= 4).mean(0), "g6": (pos <= 6).mean(0), "cai": (pos > n - 4).mean(0),
                         "pos_media": pos.mean(0)}, index=clubes)


def main(temporada=2026):
    con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
    m = json.loads((ROOT / "data" / "processed" / "modelo2.json").read_text())
    j = pd.read_sql(JOGOS, con, params=[temporada])
    elo = pd.read_sql(f"SELECT date(data, '-3 hours') dia, mandante, visitante, elo_mandante, elo_visitante FROM elo2 WHERE substr(data, 1, 4) >= '{temporada}' ORDER BY data", con)
    lados = pd.concat([elo[["dia", "mandante", "elo_mandante"]].set_axis(["dia", "clube", "elo"], axis=1),
                       elo[["dia", "visitante", "elo_visitante"]].set_axis(["dia", "clube", "elo"], axis=1)]).sort_values("dia")
    clubes = sorted(set(j.mandante) | set(j.visitante))
    final = pd.read_sql("SELECT clube FROM classificacao WHERE temporada = ? ORDER BY posicao", con, params=[temporada]).clube.tolist()
    ult = int(j.rodada.max())
    linhas = []
    rng = np.random.default_rng(2026)
    for r in range(0, ult + 1):
        corte = (pd.to_datetime(j[j.rodada == max(r, 1)].data).median() + pd.Timedelta(days=2 if r else -1)).strftime("%Y-%m-%d")
        feitos = j[(j.data < corte) & (j.status == "finished")]
        resto = j[~j.index.isin(feitos.index)]
        t = tabela(clubes if len(resto) else final, feitos)  # no fim, o empate em tudo segue o desempate oficial
        # força de cada clube no corte: o Elo de antes do primeiro jogo dele depois do corte (ou o final)
        R = {c: lados[(lados.clube == c) & (lados.dia >= corte)].elo.iloc[0] if ((lados.clube == c) & (lados.dia >= corte)).any() else m["ratings"][c] for c in clubes}
        ch = simular(t, resto, R, m, rng) if len(resto) else pd.DataFrame({"titulo": (t.pos == 1).astype(float), "g4": (t.pos <= 4).astype(float), "g6": (t.pos <= 6).astype(float),
                                                                            "cai": (t.pos > len(clubes) - 4).astype(float), "pos_media": t.pos.astype(float)})
        out = t.join(ch).join(pd.Series(R, name="elo"))
        out.insert(0, "data_corte", corte); out.insert(0, "rodada", r)
        linhas.append(out.rename_axis("clube").reset_index())
        lider = out.sort_values("titulo").iloc[-1]
        print(f"rodada {r:2d} (até {corte}): {len(feitos)} jogos; mais provável campeão {lider.name} {lider.titulo:.0%}")
    d = pd.concat(linhas)
    d[["titulo", "g4", "g6", "cai"]] = d[["titulo", "g4", "g6", "cai"]].round(4)
    d[["pos_media", "elo"]] = d[["pos_media", "elo"]].round(1)
    d.to_csv(ROOT / "data" / "processed" / "painel" / "por_rodada.csv", index=False)
    return d


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
