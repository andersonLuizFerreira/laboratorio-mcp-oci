import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

import server


class AgendaToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        base = Path(self.temp.name)
        self.read_token = base / "read"
        self.write_token = base / "write"
        self.read_token.write_text("token-leitura", encoding="utf-8")
        self.write_token.write_text("token-escrita", encoding="utf-8")
        self.paths = (
            patch.object(server, "TOKEN_PATH", self.read_token),
            patch.object(server, "WRITE_TOKEN_PATH", self.write_token),
        )
        for item in self.paths:
            item.start()

    def tearDown(self):
        for item in reversed(self.paths):
            item.stop()
        self.temp.cleanup()

    def test_busca_por_nome_e_telefone(self):
        respostas = [
            io.StringIO('[{"id":1,"nome":"Contato Fictício","telefone":"(00) 90000-0001"}]'),
            io.StringIO('[{"id":1,"nome":"Contato Fictício","telefone":"(00) 90000-0001"}]'),
            io.StringIO("[]"),
        ]
        with patch.object(server, "urlopen", side_effect=respostas) as abrir:
            por_nome = server.buscar_contatos(nome="contato fictício")
            por_telefone = server.buscar_contatos(telefone="00 90000-0001")
            inexistente = server.buscar_contatos(nome="Inexistente")

        self.assertEqual(len(por_nome), 1)
        self.assertEqual(por_nome, por_telefone)
        self.assertEqual(inexistente, [])
        self.assertIn("nome=contato+fict%C3%ADcio", abrir.call_args_list[0].args[0].full_url)
        self.assertIn("telefone=00+90000-0001", abrir.call_args_list[1].args[0].full_url)

    def test_busca_preserva_multiplos_resultados(self):
        resposta = io.StringIO(json.dumps([
            {"id": 1, "nome": "Nome de Teste A", "telefone": "00000000001"},
            {"id": 2, "nome": "Nome de Teste B", "telefone": "00000000002"},
        ]))
        with patch.object(server, "urlopen", return_value=resposta):
            resultado = server.buscar_contatos(nome="Nome de Teste")
        self.assertEqual([item["id"] for item in resultado], [1, 2])

    def test_busca_exige_exatamente_um_criterio(self):
        with self.assertRaises(ValueError):
            server.buscar_contatos()
        with self.assertRaises(ValueError):
            server.buscar_contatos(nome="A", telefone="1")

    def test_leitura_nao_autoriza_escrita(self):
        somente_leitura = SimpleNamespace(scopes=["mcp:read"])
        with patch.object(server, "get_access_token", return_value=somente_leitura):
            with self.assertRaises(PermissionError):
                server.cadastrar_contato("Contato Fictício", "00000000001")
            with self.assertRaises(PermissionError):
                server.editar_contato(1, nome="Outro Nome")

    def test_cadastro_e_edicao_parcial_com_escrita(self):
        token = SimpleNamespace(scopes=["mcp:read", "mcp:write"])
        respostas = [
            io.StringIO('{"id":3,"nome":"Contato Fictício","telefone":"00000000003"}'),
            io.StringIO('{"id":3,"nome":"Nome Alterado","telefone":"00000000003"}'),
        ]
        with patch.object(server, "get_access_token", return_value=token), patch.object(
            server, "urlopen", side_effect=respostas
        ) as abrir:
            criado = server.cadastrar_contato(
                "Contato Fictício",
                "00000000003",
            )
            editado = server.editar_contato(3, nome="Nome Alterado")

        self.assertEqual(criado["id"], 3)
        self.assertEqual(editado["telefone"], "00000000003")
        cadastro = abrir.call_args_list[0].args[0]
        edicao = abrir.call_args_list[1].args[0]
        self.assertEqual(cadastro.method, "POST")
        self.assertEqual(edicao.method, "PATCH")
        self.assertEqual(
            cadastro.get_header("X-mcp-write-token"),
            "token-escrita",
        )
        self.assertNotIn("telefone", json.loads(edicao.data))

    def test_conflito_da_api_e_apresentado_sem_sobrescrever(self):
        corpo = io.BytesIO(json.dumps({
            "detail": (
                "Nome ou telefone já pertence a outro contato. "
                "Consulte os resultados e confirme o ID antes de editar."
            )
        }).encode())
        erro = HTTPError(
            "http://api:8000/mcp/contatos",
            409,
            "Conflict",
            {},
            corpo,
        )
        token = SimpleNamespace(scopes=["mcp:read", "mcp:write"])
        with patch.object(server, "get_access_token", return_value=token), patch.object(
            server, "urlopen", side_effect=erro
        ):
            with self.assertRaisesRegex(ValueError, "HTTP 409"):
                server.cadastrar_contato("Duplicado", "00000000004")

    def test_edicao_exige_campo(self):
        token = SimpleNamespace(scopes=["mcp:read", "mcp:write"])
        with patch.object(server, "get_access_token", return_value=token):
            with self.assertRaises(ValueError):
                server.editar_contato(1)
