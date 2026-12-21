"""Monta dist/painel.html: o painel interativo num único arquivo, com os dados embutidos, que abre offline.

Uso: .venv/bin/python scripts/montar_painel_html.py <caminho do d3.min.js> [--derivados]
--derivados gera a versão sem dados de terceiros, própria para divulgar.
O painel (painel/index.html) é só a página; este script junta d3, um pequeno motor (`dash`) e os CSVs de data/processed/painel.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "processed" / "painel"
# nome usado na página -> arquivo; o que não está aqui usa o próprio nome
ALIAS = {"sim": "simulacao", "hist": "classificacao_hist", "rodadas": "por_rodada", "art": "artilheiros",
         "copa_art": "copas_artilheiros", "copa_camp": "copas_campeoes", "copa_clubes": "copas_clubes",
         "copa_jogos": "copas_jogos", "dif": "dificuldade_2026", "elo": "elo_mensal", "era_clubes": "epocas_clubes",
         "era_selecao": "epocas_selecao", "indice": "indice_jogadores", "jog_info": "jogadores_info",
         "pg": "pontos_gerados", "prev": "previsoes", "rodizio": "rodizio26", "valid": "validacao",
         "zona": "zona_libertadores", "ult_cen": "ultima_cenarios", "ult_jogos": "ultima_jogos",
         "ult_sens": "ultima_sensibilidade"}
CALC = {"resumo_clube", "art_total", "dif_resto", "eras"}
# versão para o portfólio: sem estatística de jogadores nem dados de terceiros (FotMob, Cartola, Transfermarkt, ESPN por jogador)
TIRAR = [("section", "jogadores"), ("div", "xg-times"), ("div", "artilheiros-clube"), ("div", "melhores-clube"),
         ("div", "artilharia-ano"), ("div", "copa-art")]


PROIBIDAS = {"detalhe", "chutes_jog", "gols_mapa", "xg_times", "jog_info", "lesionados", "mercado", "elenco26", "rodizio", "duplas",
             "fichas", "fichas_copas", "indice", "pg", "art", "copa_art"}


def tirar(html, tag, id_):
    """Remove o elemento <tag id=...> inteiro (conta as aberturas e fechamentos da mesma tag)."""
    m = re.search(rf'<{tag}\b[^>]*\bid="{id_}"', html)
    ini, nivel, pos = m.start(), 0, m.start()
    for x in re.finditer(rf"<{tag}\b|</{tag}>", html[ini:]):
        nivel += 1 if x.group().startswith("<" + tag) else -1
        if nivel == 0:
            return html[:ini] + html[ini + x.end():]
    raise ValueError(id_)


MOTOR = r"""
window.dash = (() => {
  const brutos = {}, calcs = {}, cache = {}, desenhos = {};
  const num = /^-?\d+(\.\d+)?$/;
  const fonte = (n) => {
    if (!(n in brutos)) {
      const el = document.querySelector(`script[data-fonte="${n}"]`);
      brutos[n] = el ? d3.csvParse(el.textContent, (r) => { for (const k in r) r[k] = r[k] === '' ? null : num.test(r[k]) ? +r[k] : r[k]; return r; }) : null;
    }
    return brutos[n];
  };
  const dados = (n) => {
    if (n in cache) return cache[n];
    let v;
    if (calcs[n]) { const ins = calcs[n].inputs.map((i) => dados(i).data); v = ins.some((x) => !x) ? null : calcs[n].fn(...ins); }
    else v = fonte(n);
    return (cache[n] = { status: v ? 'ok' : 'missing', data: v || [] });
  };
  const preencher = (el) => {
    const d = dados(el.dataset.source), f = el.dataset.field, r = d.data[+el.dataset.row || 0];
    if (el.dataset.draw && !el.dataset.field) return;
    if (r && f) el.textContent = r[f] ?? '';
  };
  const rodar = (nome, so) => {
    const fn = desenhos[nome]; if (!fn) return;
    (so ? [so] : document.querySelectorAll(`[data-draw="${nome}"]`)).forEach((el) => {
      try { fn(el); } catch (e) { console.error('desenho', nome, e); }
    });
  };
  return {
    data: dados,
    calc: (n, o) => { calcs[n] = o; delete cache[n]; },
    draw: (nome, fn) => { if (fn) desenhos[nome] = fn; rodar(nome); },
    setLink: () => {},
    iniciar: () => {
      document.querySelectorAll('[data-source][data-field][data-row]').forEach(preencher);
      // gráficos desenhados numa aba escondida saem com largura errada; redesenha quando a largura real aparece ou muda
      const larg = new WeakMap();
      const ro = new ResizeObserver((es) => es.forEach((e) => {
        const w = Math.round(e.contentRect.width);
        if (larg.get(e.target) !== w) { larg.set(e.target, w); if (w) rodar(e.target.dataset.draw, e.target); }  // largura 0 = aba escondida
      }));
      document.querySelectorAll('.bn-chart[data-draw]').forEach((el) => ro.observe(el));
    },
  };
})();
"""


def main():
    d3js = Path(sys.argv[1]).read_text()
    html = (ROOT / "painel" / "index.html").read_text()
    derivados = "--derivados" in sys.argv
    if derivados:
        for tag, id_ in TIRAR:
            html = tirar(html, tag, id_)
        html = re.sub(r'\s*<button[^>]*data-aba="jogadores"[^>]*>.*?</button>', "", html)
        html = tirar(html, "details", "m-ind")  # índice de jogadores
        html = re.sub(r"\s*<tr>(?:(?!</tr>).)*?(?:FotMob|Cartola|FBref|Transfermarkt)(?:(?!</tr>).)*?</tr>", "", html, flags=re.S)
        html = re.sub(r'\s*<p class="bn-nota"[^>]*>(?:(?!</p>).)*?FBref(?:(?!</p>).)*?</p>', "", html, flags=re.S)
        n = iter(range(1, 99))
        html = re.sub(r"<summary>\d+\. ", lambda m: f"<summary>{next(n)}. ", html)  # renumera as seções que restaram
    usados = set(re.findall(r"dash\.data\('([a-z_0-9]+)'", html))

    usados |= set(re.findall(r"data-source=\"([a-z_0-9 ]+)\"", html)) and {s for g in re.findall(r"data-source=\"([a-z_0-9 ]+)\"", html) for s in g.split()}
    usados |= set(re.findall(r"inputs: \[([^\]]*)\]", html)) and {s.strip(" '") for g in re.findall(r"inputs: \[([^\]]*)\]", html) for s in g.split(",")}
    dados = ""
    for n in sorted(usados - CALC - (PROIBIDAS if derivados else set())):
        f = CSV / f"{ALIAS.get(n, n)}.csv"
        if not f.exists():
            print("sem dados:", n)
            continue
        dados += f'<script type="text/csv" data-fonte="{n}">{f.read_text()}</script>\n'
    saida = (f'<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
             f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>Brasileirão em Números</title>\n'
             f'<script>{d3js}</script>\n<script>{MOTOR}</script>\n{dados}</head>\n<body style="margin:0"><div id="dash-root">\n{html}\n</div>'
             f'<script>dash.iniciar();</script></body></html>\n')
    (ROOT / "dist").mkdir(exist_ok=True)
    destino = ROOT / "dist" / ("painel-derivados.html" if derivados else "painel.html")
    destino.write_text(saida)
    print(destino.name, round(len(saida) / 1e6, 1), "MB")


main()
