"""Contratos HTTP da agenda com conexões PostgreSQL simuladas."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

# A API lê o arquivo de credenciais ao importar o módulo de sessão.
with TemporaryDirectory() as fixture_dir:
    credenciais = Path(fixture_dir) / "auth.json"
    credenciais.write_text('{"usuario":"fixture","senha_hash":"nao-usado-nestes-testes"}', encoding="utf-8")
    with patch.dict(os.environ, {"AUTH_CREDENTIALS_FILE": str(credenciais)}):
        from app import main


class AgendaAPITests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        read, write = Path(temp.name) / "read", Path(temp.name) / "write"
        read.write_text("somente-leitura", encoding="utf-8")
        write.write_text("somente-escrita", encoding="utf-8")
        self.read = {"X-MCP-Token": "somente-leitura"}
        self.write = {"X-MCP-Write-Token": "somente-escrita"}
        self.enterContext(patch.object(main, "MCP_TOKEN_PATH", read))
        self.enterContext(patch.object(main, "MCP_WRITE_TOKEN_PATH", write))
        self.db = self.enterContext(patch.object(main, "conectar"))
        self.cursor = MagicMock()
        self.db.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = self.cursor
        self.client = self.enterContext(TestClient(main.app))
        self.pessoa = {"id": 1, "nome": "Contato fictício", "telefone": "(00) 00000-0000"}

    def test_busca_por_nome_e_telefone(self):
        self.cursor.fetchall.return_value = [self.pessoa]
        for criterio in ({"nome": "contato"}, {"telefone": "(00) 00000-0000"}):
            resposta = self.client.get("/mcp/contatos/busca", headers=self.read, params=criterio)
            self.assertEqual(resposta.status_code, 200)
            self.assertEqual(resposta.json(), [self.pessoa])
            self.assertEqual(resposta.headers["cache-control"], "no-store")
        self.assertEqual(self.cursor.execute.call_args.args[1], ("00000000000",))

    def test_validacao_e_rotas_protegidas(self):
        self.assertEqual(self.client.get("/mcp/contatos/busca", params={"nome": "x"}).status_code, 403)
        self.assertEqual(self.client.get("/mcp/contatos/busca", headers=self.read).status_code, 422)
        self.assertEqual(self.client.post("/mcp/contatos", headers=self.read, json={
            "nome": "Teste", "telefone": "000"
        }).status_code, 403)
        self.assertEqual(self.client.patch("/mcp/contatos/1", headers=self.write, json={}).status_code, 422)
        self.assertEqual(self.client.delete("/mcp/contatos/1", headers=self.write).status_code, 405)
        self.db.assert_not_called()

    def test_cadastro_duplicata_e_edicao_parcial(self):
        self.cursor.fetchone.return_value = self.pessoa
        dados = {k: self.pessoa[k] for k in ("nome", "telefone")}
        criada = self.client.post("/mcp/contatos", headers=self.write, json=dados)
        self.assertEqual(criada.status_code, 201)
        self.cursor.execute.side_effect = UniqueViolation("conflito fictício")
        duplicata = self.client.post("/mcp/contatos", headers=self.write, json=dados)
        self.assertEqual(duplicata.status_code, 409)
        self.assertNotIn("conflito fictício", duplicata.text)
        self.cursor.execute.side_effect = None
        parcial = self.client.patch("/mcp/contatos/1", headers=self.write, json={"nome": "Novo nome"})
        self.assertEqual(parcial.status_code, 200)
        self.assertEqual(self.cursor.execute.call_args.args[1], ("Novo nome", None, 1))
        self.cursor.fetchone.return_value = None
        ausente = self.client.patch("/mcp/contatos/2", headers=self.write, json={"nome": "Outro"})
        self.assertEqual(ausente.status_code, 404)
