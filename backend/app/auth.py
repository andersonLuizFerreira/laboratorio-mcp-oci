import json
import os
import secrets
import hashlib
import logging
import psycopg
import math
import time

from datetime import datetime, timedelta, timezone
from app.db import conectar
from pathlib import Path
from pwdlib import PasswordHash
from fastapi import HTTPException, Request
from collections import deque
from threading import Lock


logger = logging.getLogger(__name__)

# Lê o usuário e o hash do arquivo montado pelo Docker.
caminho = Path(os.environ["AUTH_CREDENTIALS_FILE"])
credenciais = json.loads(caminho.read_text(encoding="utf-8"))

USUARIO = credenciais["usuario"]
SENHA_HASH = credenciais["senha_hash"]

verificador = PasswordHash.recommended()

MAX_TENTATIVAS = 5
JANELA_SEGUNDOS = 60

tentativas_login = deque()
trava_login = Lock()

def verificar_credenciais(usuario: str, senha: str) -> bool:
    # Verifica a senha mesmo quando o usuário informado está incorreto.
    senha_correta = verificador.verify(senha, SENHA_HASH)

    usuario_correto = secrets.compare_digest(
        usuario.encode("utf-8"),
        USUARIO.encode("utf-8"),
    )

    return usuario_correto and senha_correta

def calcular_hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def criar_sessao() -> tuple[str, str]:
    # Gera tokens independentes para a sessão e para proteção CSRF.
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    expira_em = datetime.now(timezone.utc) + timedelta(hours=8)

    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO public.sessoes (
                    token_hash, csrf_token, expira_em
                )
                VALUES (%s, %s, %s)
                """,
                (calcular_hash_token(token), csrf_token, expira_em),
            )

    # O token original será enviado ao navegador, não ao banco.
    return token, csrf_token


def consultar_sessao(token: str) -> str | None:
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                SELECT csrf_token
                FROM public.sessoes
                WHERE token_hash = %s
                  AND expira_em > CURRENT_TIMESTAMP
                """,
                (calcular_hash_token(token),),
            )
            sessao = cursor.fetchone()

    if sessao is None:
        return None

    return sessao[0]


def encerrar_sessao(token: str) -> None:
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM public.sessoes
                WHERE token_hash = %s
                """,
                (calcular_hash_token(token),),
            )
            
def exigir_sessao(request: Request) -> str:
    token = request.cookies.get("sessao")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Login necessário.",
        )

    try:
        csrf_esperado = consultar_sessao(token)
    except psycopg.Error:
        logger.error("Falha ao consultar sessão no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível verificar a sessão.",
        ) from None

    if csrf_esperado is None:
        raise HTTPException(
            status_code=401,
            detail="Sessão inválida ou expirada.",
        )

    # Operações que alteram dados exigem também o token CSRF.
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        csrf_recebido = request.headers.get("X-CSRF-Token")

        if not csrf_recebido or not secrets.compare_digest(
            csrf_recebido.encode("utf-8"),
            csrf_esperado.encode("utf-8"),
        ):
            raise HTTPException(
                status_code=403,
                detail="Token CSRF inválido.",
            )

    return csrf_esperado

def limitar_tentativas_login() -> None:
    agora = time.monotonic()

    with trava_login:
        # Remove as tentativas que já saíram da janela de um minuto.
        while (
            tentativas_login
            and agora - tentativas_login[0] >= JANELA_SEGUNDOS
        ):
            tentativas_login.popleft()

        if len(tentativas_login) >= MAX_TENTATIVAS:
            espera = max(
                1,
                math.ceil(
                    JANELA_SEGUNDOS - (agora - tentativas_login[0])
                ),
            )

            raise HTTPException(
                status_code=429,
                detail="Muitas tentativas de login. Aguarde e tente novamente.",
                headers={"Retry-After": str(espera)},
            )

        # Reserva a tentativa antes de conferir a senha.
        tentativas_login.append(agora)