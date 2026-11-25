"""Testes da leitura dos coletores autorizados (sem rede)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from coletar_fotmob import VERSAO, compactar, nome_coluna  # noqa: E402
from coletar_transfermarkt import ler, valor  # noqa: E402

LINHA = """<table class="items"><tbody><tr class="odd"><td><table class="inline-table"><tr><td rowspan="2"></td>
<td class="hauptlink"><a title="Rafael Tolói" href="/rafael-toloi/profil/spieler/72441">Rafael Tolói</a></td></tr>
<tr><td>Zagueiro</td></tr></table></td><td class="zentriert no-border-rechts"><a title="São Paulo FC" href="/fc-sao-paulo/startseite/verein/585">
<img src="x.png" title="São Paulo FC" alt="São Paulo FC" class="tiny_wappen" /></a></td><td class="links">Lesão nos adutores</td>
<td class="zentriert">30/11/2026</td><td class="rechts">€800mil</td></tr></tbody>"""


class Transfermarkt(unittest.TestCase):
    def test_valor(self):
        self.assertEqual(valor("€800mil"), 800_000)
        self.assertEqual(valor("€7.00mi"), 7_000_000)
        self.assertIsNone(valor("-"))

    def test_linha(self):
        (r,) = ler(LINHA, "2026-11-24")
        self.assertEqual((r["tm_id"], r["nome"], r["posicao"], r["clube_tm_id"], r["lesao"], r["ate"], r["valor_eur"]),
                         (72441, "Rafael Tolói", "Zagueiro", 585, "Lesão nos adutores", "30/11/2026", 800_000))


class FotMob(unittest.TestCase):
    def test_compactar_guarda_extras(self):
        m = {"id": "1", "round": "3", "status": {"utcTime": "2026-05-01T20:00:00Z", "scoreStr": "1 - 0"}, "home": {"name": "A"}, "away": {"name": "B"}}
        d = {"content": {"matchFacts": {"infoBox": {"Referee": {"text": "Juiz"}, "Attendance": 1000}, "events": {"events": [{"type": "Card"}]},
                                        "playerOfTheMatch": {"id": 9}},
                         "stats": {"Periods": {"All": {"stats": [{"title": "Top", "stats": [{"key": "BallPossesion", "title": "Posse", "stats": [60, 40], "type": "graph"},
                                                                                           {"key": "x", "title": "Grupo", "stats": [None, None], "type": "title"}]}]}}}}}
        g = compactar(m, d)
        self.assertEqual(g["versao"], VERSAO)
        self.assertEqual((g["infoBox"]["Attendance"], g["craque"], len(g["eventos"])), (1000, 9, 1))
        self.assertEqual(g["estat_time"], [{"grupo": "Top", "chave": "BallPossesion", "titulo": "Posse", "casa": 60, "fora": 40}])

    def test_nome_coluna(self):
        self.assertEqual(nome_coluna("Expected goals (xG)"), "expected_goals__xg")
        self.assertEqual(nome_coluna("FotMob rating"), "fotmob_rating")


if __name__ == "__main__":
    unittest.main()
