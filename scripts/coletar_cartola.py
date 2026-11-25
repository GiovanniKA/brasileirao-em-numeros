"""Scouts do Cartola FC rodada a rodada, direto da API pública, com autorização do Cartola FC (24/11/2026).

Condições (docs/autorizacoes): uso pessoal, frequência razoável, sem redistribuir base bruta, citar o Cartola FC.
Baixa só as rodadas encerradas que ainda não estão no disco (uma consulta por rodada, pausa de 2 s).

    .venv/bin/python scripts/coletar_cartola.py

Saídas: data/raw/cartola_api/<ano>/rodada-<n>.json (scouts da própria rodada, não acumulados; o cartola.py usa esses
arquivos quando cobrem mais rodadas que o repositório caRtola) e mercado-<n>.json, a situação de cada jogador antes da
rodada n (provável, dúvida, suspenso, contundido), com preço e média. data/processed/cartola_status.csv junta todas.
"""
import json
import time
import urllib.request
from datetime import datetime
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw" / "cartola_api"
API = "https://api.cartola.globo.com"


def get(caminho: str):
    time.sleep(2)
    req = urllib.request.Request(API + caminho, headers={"User-Agent": "Mozilla/5.0 (projeto pessoal de estatistica)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    try:
        st = get("/mercado/status")
    except OSError as e:
        print("Cartola: sem rede, mantive o que havia:", e)
        return
    ano = st.get("temporada") or datetime.now().year
    # mercado aberto (1): a rodada anterior acabou; fechado (2): a rodada atual está em jogo
    ultima = st["rodada_atual"] - 1
    pasta = RAW / str(ano)
    pasta.mkdir(parents=True, exist_ok=True)
    novas = 0
    for r in range(1, ultima + 1):
        p = pasta / f"rodada-{r}.json"
        if p.exists():
            continue
        try:
            d = get(f"/atletas/pontuados/{r}")
        except OSError as e:
            print(f"Cartola: parei na rodada {r} ({e})")
            break
        if not d.get("atletas"):
            continue
        p.write_text(json.dumps({"rodada": r, "atletas": d["atletas"], "clubes": {k: {"abreviacao": v.get("abreviacao"), "slug": v.get("slug")}
                                                                                  for k, v in (d.get("clubes") or {}).items()}}))
        novas += 1
    print(f"Cartola {ano}: {novas} rodadas novas; última encerrada {ultima}")
    # situação dos jogadores antes da rodada atual: uma foto por rodada, refeita se tiver mais de 6 h (a lista muda até o jogo)
    p = pasta / f"mercado-{st['rodada_atual']}.json"
    if not p.exists() or time.time() - p.stat().st_mtime > 6 * 3600:
        try:
            m = get("/atletas/mercado")
            ST = {int(k): v["nome"] for k, v in (m.get("status") or {}).items()}
            CL = {int(k): v.get("abreviacao") for k, v in (m.get("clubes") or {}).items()}
            p.write_text(json.dumps([{"rodada": st["rodada_atual"], "atleta_id": a["atleta_id"], "apelido": a.get("apelido"), "clube_sigla": CL.get(a.get("clube_id")),
                                      "posicao_id": a.get("posicao_id"), "status": ST.get(a.get("status_id")), "preco": a.get("preco_num"),
                                      "media": a.get("media_num"), "jogos": a.get("jogos_num")} for a in m.get("atletas") or []]))
            print(f"Cartola: situação dos jogadores antes da rodada {st['rodada_atual']} guardada")
        except OSError as e:
            print("Cartola: não consegui a situação dos jogadores:", e)
    linhas = [x for f in sorted(pasta.glob("mercado-*.json")) for x in json.loads(f.read_text())]
    if linhas:
        import pandas as pd
        out = Path(__file__).resolve().parent.parent / "data" / "processed" / "cartola_status.csv"
        pd.DataFrame(linhas).assign(temporada=ano).to_csv(out, index=False)


if __name__ == "__main__":
    main()
