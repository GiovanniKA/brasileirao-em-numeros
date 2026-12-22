"""Peças das análises de fechamento: tabelas final e por rodada, e regra de quem já está rebaixado."""
import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from build_db import VIEWS, corrigir_placares  # noqa: E402
from por_rodada import JOGOS, tabela  # noqa: E402
from rebaixado import ja_rebaixados  # noqa: E402


class TestTabela(unittest.TestCase):
    def test_pontos_e_desempate(self):
        jogos = pd.DataFrame({"mandante": ["A", "B", "C"], "visitante": ["B", "C", "A"], "gm": [2, 1, 0], "gv": [0, 1, 3]})
        t = tabela(["A", "B", "C"], jogos)
        self.assertEqual(t.loc["A", "pts"], 6)
        self.assertEqual(t.loc["B", "pts"], 1)
        self.assertEqual(t.loc["C", "pts"], 1)
        self.assertEqual(list(t.index), ["A", "B", "C"])  # B e C: 1 ponto e 0 vitória; B tem saldo -2, C tem -3
        self.assertEqual(t.loc["A", "saldo"], 5)

    def test_sem_jogos(self):
        t = tabela(["A", "B"], pd.DataFrame(columns=["mandante", "visitante", "gm", "gv"]))
        self.assertTrue((t.pts == 0).all())


def banco(linhas):
    con = sqlite3.connect(":memory:")
    pd.DataFrame(linhas, columns=["temporada", "rodada", "data", "data_hora_utc", "mandante", "visitante", "gols_mandante", "gols_visitante"]) \
        .assign(partida_id=range(len(linhas)), status="finished").to_sql("partidas", con, index=False)
    con.executescript(VIEWS)
    return con


class TestTabelaFinal(unittest.TestCase):
    def test_pontos_do_stjd(self):
        # em campo a Portuguesa faz 4 pontos e o Fluminense 1; com os 4 tirados em 2013, ela fica atrás
        jogos = [("Portuguesa", "Nautico", 1, 0), ("Portuguesa", "Fluminense", 0, 0)]
        for ano, esperado in ((2013, [("Fluminense", 1), ("Portuguesa", 0), ("Nautico", 0)]),
                              (2012, [("Portuguesa", 4), ("Fluminense", 1), ("Nautico", 0)])):
            con = banco([(ano, 1, f"{ano}-12-01", None, *j) for j in jogos])
            self.assertEqual(con.execute("SELECT clube, pontos FROM classificacao ORDER BY posicao").fetchall(), esperado)

    def test_placar_corrigido_de_2003(self):
        p = pd.DataFrame({"temporada": [2003, 2004], "mandante": "Athletico-PR", "visitante": "Criciuma", "gols_mandante": 4, "gols_visitante": 2})
        corrigir_placares(p)
        self.assertEqual(p.gols_mandante.tolist(), [5, 4])  # só o jogo de 2003
        self.assertEqual(p.gols_visitante.tolist(), [2, 2])

    def test_rebaixados_de_2003(self):
        # a regra mora no JavaScript do painel: a tabela do ano e a contagem por clube usam a mesma função
        html = (Path(__file__).resolve().parent.parent / "painel" / "index.html").read_text(encoding="utf-8")
        self.assertIn("bn.quedas = (ano) => (+ano === 2003 ? 2 : 4);", html)
        self.assertIn("n.get(r.temporada) - bn.quedas(r.temporada)", html)
        self.assertIn("+r.posicao > n - bn.quedas(r.temporada)", html)

    def test_desempate_de_2026(self):
        con = banco([(2026, 1, "2026-07-17", None, "Mirassol", "Gremio", 1, 0), (2026, 2, "2026-12-02", None, "Gremio", "Mirassol", 1, 0)])
        self.assertEqual(con.execute("SELECT clube, posicao FROM classificacao ORDER BY posicao").fetchall(), [("Mirassol", 1), ("Gremio", 2)])


class TestDataDaRodada(unittest.TestCase):
    def test_data_de_brasilia(self):
        con = banco([(2026, 1, "2026-01-30", "2026-01-30T00:30Z", "A", "B", 1, 0),    # 21h30 do dia 29
                     (2026, 1, "2026-01-29", "2026-01-29T22:00Z", "C", "D", 1, 0),    # 19h do mesmo dia
                     (2026, 4, "2026-07-17", "2026-02-25T00:30Z", "E", "F", 1, 0)])   # remarcado: vale a data nova
        j = pd.read_sql(JOGOS, con, params=[2026]).set_index("mandante").data
        self.assertEqual(j.to_dict(), {"A": "2026-01-29", "C": "2026-01-29", "E": "2026-07-17"})


class TestRebaixados(unittest.TestCase):
    def _con(self, pontos, jogos):
        con = sqlite3.connect(":memory:")
        pd.DataFrame({"temporada": 2030, "clube": [f"c{i}" for i in range(len(pontos))], "pontos": pontos, "jogos": jogos}) \
            .to_sql("classificacao", con, index=False)
        return con

    def test_matematicamente_rebaixado(self):
        # 20 clubes, 37 jogos: c19 alcança no máximo 23 e 19 clubes já têm mais; c18 (40) ainda alcança 43
        pontos = [60] * 16 + [42, 41, 40, 20]
        self.assertEqual(ja_rebaixados(self._con(pontos, [37] * 20), 2030), {"c19"})

    def test_ainda_vivo(self):
        pontos = [60] * 16 + [22, 21, 21, 20]  # só 16 clubes passam de 23 pontos
        self.assertEqual(ja_rebaixados(self._con(pontos, [37] * 20), 2030), set())


if __name__ == "__main__":
    unittest.main()
