"""Peças das análises de fechamento: tabela por rodada e regra de quem já está rebaixado."""
import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from por_rodada import tabela  # noqa: E402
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
