import json
import os
import secrets

from pathlib import Path
from pwdlib import PasswordHash

# Lê o usuário e o hash do arquivo montado pelo Docker.
caminho = Path(os.environ["AUTH_CREDENTIALS_FILE"])
credenciais = json.loads(caminho.read_text(encoding="utf-8"))

USUARIO = credenciais["usuario"]
SENHA_HASH = credenciais["senha_hash"]

verificador = PasswordHash.recommended()


def verificar_credenciais(usuario: str, senha: str) -> bool:
    # Verifica a senha mesmo quando o usuário informado está incorreto.
    senha_correta = verificador.verify(senha, SENHA_HASH)

    usuario_correto = secrets.compare_digest(
        usuario.encode("utf-8"),
        USUARIO.encode("utf-8"),
    )

    return usuario_correto and senha_correta