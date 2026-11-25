"""Lesionados atuais do Brasileirão no Transfermarkt, com autorização do Transfermarkt (24/11/2026).

Condições (docs/autorizacoes): uso pessoal, coleta gradual e razoável, sem redistribuir, citar o Transfermarkt.
Uma página por execução (a lista da liga inteira). Cada coleta fica guardada com a data, então dá para montar o
histórico de quem esteve fora em cada rodada.

    .venv/bin/python scripts/coletar_transfermarkt.py

Saídas: data/raw/transfermarkt_web/lesionados-<data>.html e data/processed/lesionados.csv (todas as coletas)
"""
import html
import re
import sqlite3
import time
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "transfermarkt_web"
URL = "https://www.transfermarkt.com.br/campeonato-brasileiro-serie-a/verletztespieler/wettbewerb/BRA1"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"}


def valor(s: str):
    m = re.match(r"€([\d.,]+)(mil|mi)", s.replace(" ", ""))
    return float(m.group(1).replace(",", ".")) * (1e6 if m.group(2) == "mi" else 1e3) if m else None


def ler(texto: str, dia: str) -> list:
    tab = texto[texto.find('<table class="items">'):]
    tab = tab[:tab.find("</tbody>")]
    linhas = []
    for bloco in re.split(r'<tr class="(?:odd|even)">', tab)[1:]:
        jog = re.search(r'href="/[^"]+/profil/spieler/(\d+)">([^<]+)</a>', bloco)
        clube = re.search(r'href="/[^"]+/startseite/verein/(\d+)">\s*<img[^>]+title="([^"]+)"', bloco)
        pos = re.search(r"</tr>\s*<tr>\s*<td>([^<]+)</td>", bloco)
        tds = re.findall(r'<td class="(?:links|zentriert|rechts)">([^<]*)</td>', bloco)
        if not jog:
            continue
        linhas.append({"data_coleta": dia, "tm_id": int(jog.group(1)), "nome": html.unescape(jog.group(2)).strip(),
                       "posicao": pos.group(1).strip() if pos else None, "clube_tm_id": int(clube.group(1)) if clube else None,
                       "clube": html.unescape(clube.group(2)) if clube else None, "lesao": html.unescape(tds[0]).strip() if tds else None,
                       "ate": tds[1].strip() or None if len(tds) > 1 else None, "valor_eur": valor(tds[2]) if len(tds) > 2 else None})
    return linhas


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    hoje = date.today().isoformat()
    p = RAW / f"lesionados-{hoje}.html"
    if not p.exists():
        time.sleep(3)
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=30) as r:
                p.write_bytes(r.read())
        except OSError as e:
            print("Transfermarkt: sem acesso, mantive as coletas anteriores:", e)
    todas = [x for f in sorted(RAW.glob("lesionados-*.html")) for x in ler(f.read_text(errors="ignore"), f.stem.split("-", 1)[1])]
    d = pd.DataFrame(todas)
    if d.empty:
        print("Transfermarkt: nenhuma linha lida")
        return
    try:  # liga ao nosso jogador pelo id do Transfermarkt (já está na base aberta que usamos)
        con = sqlite3.connect(ROOT / "data" / "brasileirao.db")
        m = pd.read_sql("SELECT DISTINCT tm_id, jogador_id FROM valor_mercado WHERE jogador_id IS NOT NULL", con).drop_duplicates("tm_id")
        d = d.merge(m, on="tm_id", how="left")
    except Exception as e:  # noqa: BLE001
        print("sem ligação ao banco:", e)
    d.to_csv(ROOT / "data" / "processed" / "lesionados.csv", index=False)
    h = d[d.data_coleta == d.data_coleta.max()]
    print(f"Transfermarkt {h.data_coleta.iloc[0]}: {len(h)} lesionados, {h.jogador_id.notna().sum() if 'jogador_id' in h else 0} ligados")


if __name__ == "__main__":
    main()
