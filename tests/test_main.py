import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import (
    montar_linha_clube,
    montar_linha_jogador,
    formatar_cores,
    formatar_data,
    eh_campeonato_valido,
    processar_arquivo,
)


class TestFiltroCampeonato(unittest.TestCase):
    def test_serie_a_passa(self):
        self.assertTrue(eh_campeonato_valido("SERIE A"))

    def test_serie_b_passa(self):
        self.assertTrue(eh_campeonato_valido("SERIE B"))

    def test_campeonato_nao_permitido(self):
        self.assertFalse(eh_campeonato_valido("SEM CAMPEONATO"))

    def test_variacao_de_acento_e_maiusculas(self):
        # tem que aceitar essas variações todas como sendo a mesma coisa
        self.assertTrue(eh_campeonato_valido("Série A"))
        self.assertTrue(eh_campeonato_valido("serie a"))
        self.assertTrue(eh_campeonato_valido("SÉRIE A"))
        self.assertTrue(eh_campeonato_valido("  Serie   A  "))

    def test_campeonato_nao_string(self):
        self.assertFalse(eh_campeonato_valido(None))
        self.assertFalse(eh_campeonato_valido(123))


class TestFormatarData(unittest.TestCase):
    def test_data_valida(self):
        self.assertEqual(formatar_data("2024-01-18"), "2024-01-18")

    def test_data_formato_invalido(self):
        self.assertEqual(formatar_data("abc"), "")

    def test_data_impossivel(self):
        # 31 de fevereiro nao existe
        self.assertEqual(formatar_data("2024-02-31"), "")

    def test_data_ausente_ou_nula(self):
        self.assertEqual(formatar_data(None), "")


class TestFormatarCores(unittest.TestCase):
    def test_duas_cores(self):
        self.assertEqual(formatar_cores(["preto", "branco"]), "preto|branco")

    def test_lista_vazia(self):
        self.assertEqual(formatar_cores([]), "")

    def test_valor_nulo(self):
        self.assertEqual(formatar_cores(None), "")

    def test_tipo_inesperado_nao_quebra(self):
        self.assertEqual(formatar_cores("preto"), "")
        self.assertEqual(formatar_cores(123), "")


class TestMontarLinhas(unittest.TestCase):
    def test_clube_sem_apelido(self):
        clube = {
            "club_id": "SFC",
            "name": "Santos Futebol Clube",
            "championship": "SERIE B",
            "founding_date": "1912-04-14",
            "city": "Santos",
            "state": "SP",
            "country": "Brasil",
            "stadium": "Vila Belmiro",
            "president": "Marcelo Teixeira",
            "nickname": None,
            "colors": ["preto", "branco"],
        }
        linha = montar_linha_clube(clube)
        self.assertEqual(linha["Apelido"], "")
        self.assertEqual(linha["Cores"], "preto|branco")
        self.assertEqual(linha["Campeonato"], "SERIE B")

    def test_jogador_com_campos_faltando(self):
        jogador = {"player_id": "X-1", "name": "Jogador Sem Dados"}
        linha = montar_linha_jogador(jogador, "X")
        self.assertEqual(linha["Id do Clube"], "X")
        self.assertEqual(linha["Idade"], "")
        self.assertEqual(linha["Gols"], "")
        self.assertEqual(linha["Data de Estreia"], "")
        self.assertEqual(linha["Posição"], "")
        self.assertEqual(linha["Número da Camisa"], "")


class TestProcessarArquivo(unittest.TestCase):
    def setUp(self):
        self.pasta_tmp = Path(tempfile.mkdtemp())

    def _roda(self, linhas):
        arquivo_entrada = self.pasta_tmp / "entrada.jsonl"
        arquivo_entrada.write_text("\n".join(linhas), encoding="utf-8")
        processar_arquivo(arquivo_entrada, self.pasta_tmp)

        with open(self.pasta_tmp / "clubs.csv", newline="", encoding="utf-8") as f:
            clubes = list(csv.DictReader(f))
        with open(self.pasta_tmp / "players.csv", newline="", encoding="utf-8") as f:
            jogadores = list(csv.DictReader(f))
        return clubes, jogadores

    def test_clube_sem_jogadores(self):
        linhas = [
            '{"club_id":"AVA","name":"Avai","championship":"SERIE B",'
            '"founding_date":"1923-09-01","city":"Florianopolis","state":"SC",'
            '"country":"Brasil","stadium":"Ressacada","president":"Julio",'
            '"nickname":"Leao","colors":["azul","branco"],"players":[]}'
        ]
        clubes, jogadores = self._roda(linhas)
        self.assertEqual(len(clubes), 1)
        self.assertEqual(len(jogadores), 0)

    def test_campeonato_nao_permitido_exclui_tudo(self):
        linhas = [
            '{"club_id":"NAC","name":"Nacional","championship":"SEM CAMPEONATO",'
            '"players":[{"player_id":"P1","name":"Fulano"}]}'
        ]
        clubes, jogadores = self._roda(linhas)
        self.assertEqual(len(clubes), 0)
        self.assertEqual(len(jogadores), 0)

    def test_linha_json_invalida_nao_derruba_processamento(self):
        linhas = [
            "{isso nao e um json valido",
            '{"club_id":"SFC","name":"Santos","championship":"SERIE B","players":[]}',
        ]
        clubes, jogadores = self._roda(linhas)
        self.assertEqual(len(clubes), 1)
        self.assertEqual(clubes[0]["Id do Clube"], "SFC")

    def test_item_de_players_que_nao_e_objeto_e_ignorado(self):
        linhas = [
            '{"club_id":"SFC","name":"Santos","championship":"SERIE B",'
            '"players":["isso nao e um jogador", {"player_id":"P1","name":"Valido"}]}'
        ]
        clubes, jogadores = self._roda(linhas)
        self.assertEqual(len(jogadores), 1)
        self.assertEqual(jogadores[0]["Id do Jogador"], "P1")

    def test_escaping_de_virgula_e_aspas_no_csv(self):
        linhas = [
            '{"club_id":"CRU","name":"Cruzeiro","championship":"SERIE A",'
            '"president":"Pedro Lourenço, Filho \\"PL\\"","players":[]}'
        ]
        clubes, jogadores = self._roda(linhas)
        self.assertEqual(clubes[0]["Presidente"], 'Pedro Lourenço, Filho "PL"')

        conteudo_csv = (self.pasta_tmp / "clubs.csv").read_text(encoding="utf-8")
        self.assertIn('"Pedro Lourenço, Filho ""PL"""', conteudo_csv)


if __name__ == "__main__":
    unittest.main()
