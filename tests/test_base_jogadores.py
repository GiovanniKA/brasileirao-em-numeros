"""Testes da ligação de nomes e da base própria.  Rodar: .venv/bin/python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from base_jogadores import longo  # noqa: E402
from externos import chave, ligar  # noqa: E402

NOSSOS = pd.DataFrame({"jogador_id": [1, 2, 3, 4], "temporada": 2026, "clube": ["Bragantino", "Sao Paulo", "Atletico-MG", "Palmeiras"],
                       "nome": ["Agustín Sant'Anna", "Cédric", "Léo Silva", "Gustavo Gómez"]})


class Ligacao(unittest.TestCase):
    def test_chave_ignora_acento_apostrofo_hifen(self):
        self.assertEqual(chave("Agustín Sant'Anna"), chave("Agustin Sant Anna"))
        self.assertEqual(chave("Atlético-MG"), "atletico mg")

    def test_nome_exato_e_nome_curto(self):
        d = pd.DataFrame({"nome": ["Agustin Sant Anna", "Cédric Soares", "Gustavo Gomez"], "clube": ["Bragantino", "Sao Paulo", "Palmeiras"]})
        self.assertEqual(ligar(d, NOSSOS).tolist(), [1, 2, 4])

    def test_clube_errado_nao_liga(self):
        d = pd.DataFrame({"nome": ["Gustavo Gómez"], "clube": ["Flamengo"]})
        self.assertIsNone(ligar(d, NOSSOS).iloc[0])

    def test_dois_nomes_no_mesmo_jogador(self):
        # "Alex Silva" caía no Léo Silva pelo sobrenome; com o exato presente, só o exato fica
        d = pd.DataFrame({"nome": ["Léo Silva", "Alex Silva"], "clube": ["Atletico-MG", "Atletico-MG"]})
        self.assertEqual(ligar(d, NOSSOS).tolist(), [3, None])
        # sem nome exato, nenhum dos dois fica (vai para revisão manual)
        d = pd.DataFrame({"nome": ["Alex Silva", "Leonardo Silva"], "clube": ["Atletico-MG", "Atletico-MG"]})
        self.assertEqual(ligar(d, NOSSOS).tolist(), [None, None])


class Formato(unittest.TestCase):
    def test_longo_padroniza_e_descarta_vazio(self):
        d = pd.DataFrame({"nome": ["A", "B"], "clube": ["X", "X"], "temporada": 2026, "jogador_id": [1, None], "tk": [3, None], "it": [1, 2]})
        out = longo(d, "teste", {"desarmes": "tk", "desarmes_int": lambda x: x.tk + x.it})
        self.assertEqual(len(out), 2)  # B sem desarmes some nas duas medidas
        self.assertEqual(out.set_index("medida").valor.to_dict(), {"desarmes": 3, "desarmes_int": 4})
        self.assertEqual(set(out.columns), {"nome_fonte", "clube_fonte", "temporada", "jogador_id", "medida", "valor", "fonte"})


if __name__ == "__main__":
    unittest.main()
