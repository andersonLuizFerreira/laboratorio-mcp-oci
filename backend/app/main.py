import logging
from hmac import compare_digest
from pathlib import Path

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field

from app.auth import (
    criar_sessao,
    encerrar_sessao,
    exigir_sessao,
    limitar_tentativas_login,
    verificar_credenciais,
)
from app.db import conectar


app = FastAPI(title="Laboratório MCP")
logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MCP_TOKEN_PATH = Path("/run/secrets/mcp_api_token")

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


class Pessoa(BaseModel):
    id: int
    nome: str
    telefone: str


class PessoaEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=1, max_length=150)
    telefone: str = Field(min_length=1, max_length=30)


class LoginEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usuario: str = Field(min_length=1, max_length=150)
    senha: str = Field(min_length=1, max_length=1024)


class PessoaResumoMCP(BaseModel):
    id: int
    nome: str


def exigir_token_mcp(
    x_mcp_token: str | None = Header(default=None, alias="X-MCP-Token"),
) -> None:
    try:
        esperado = MCP_TOKEN_PATH.read_bytes().strip()
    except OSError:
        logger.error("Falha ao ler a credencial interna do MCP")
        raise HTTPException(
            status_code=503,
            detail="Consulta indisponível.",
        ) from None

    if not esperado:
        logger.error("A credencial interna do MCP está vazia")
        raise HTTPException(status_code=503, detail="Consulta indisponível.")

    if not x_mcp_token or not compare_digest(x_mcp_token.encode("utf-8"), esperado):
        raise HTTPException(status_code=403, detail="Acesso negado.")


@app.get("/", response_class=FileResponse)
def pagina_inicial():
    return FileResponse(FRONTEND_DIR / "main.html", media_type="text/html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/login")
def login(
    dados: LoginEntrada,
    response: Response,
    x_login_request: str | None = Header(default=None),
):
    if x_login_request != "1":
        raise HTTPException(
            status_code=403,
            detail="Requisição de login inválida.",
        )

    limitar_tentativas_login()

    if not verificar_credenciais(dados.usuario, dados.senha):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")

    try:
        token, csrf_token = criar_sessao()
    except psycopg.Error:
        logger.error("Falha ao criar sessão no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível iniciar a sessão.",
        ) from None

    response.set_cookie(
        key="sessao",
        value=token,
        max_age=8 * 60 * 60,
        httponly=True,
        samesite="strict",
        secure=True,
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"

    return {"mensagem": "Login realizado.", "csrf_token": csrf_token}


@app.get("/sessao")
def sessao_atual(
    response: Response,
    csrf_token: str = Depends(exigir_sessao),
):
    response.headers["Cache-Control"] = "no-store"

    return {"autenticado": True, "csrf_token": csrf_token}


@app.post("/logout", dependencies=[Depends(exigir_sessao)])
def logout(request: Request, response: Response):
    # A dependência já verificou a sessão e o token CSRF.
    token = request.cookies["sessao"]

    try:
        encerrar_sessao(token)
    except psycopg.Error:
        logger.error("Falha ao encerrar sessão no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível encerrar a sessão.",
        ) from None

    response.delete_cookie(
        key="sessao",
        path="/",
        httponly=True,
        samesite="strict",
        secure=True,
    )
    response.headers["Cache-Control"] = "no-store"

    return {"mensagem": "Logout realizado."}


@app.get(
    "/pessoas",
    response_model=list[Pessoa],
    dependencies=[Depends(exigir_sessao)],
)
def listar_pessoas(
    limite: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT id, nome, telefone
                    FROM public.pessoas
                    ORDER BY id
                    LIMIT %s OFFSET %s
                    """,
                    (limite, offset),
                )
                return cursor.fetchall()
    except psycopg.Error:
        logger.error("Falha ao consultar pessoas no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar as pessoas.",
        ) from None


@app.get(
    "/mcp/pessoas",
    response_model=list[PessoaResumoMCP],
    dependencies=[Depends(exigir_token_mcp)],
)
def listar_pessoas_mcp(
    response: Response,
    limite: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT id, nome
                    FROM public.pessoas
                    ORDER BY id
                    LIMIT %s OFFSET %s
                    """,
                    (limite, offset),
                )
                pessoas = cursor.fetchall()
    except psycopg.Error:
        logger.error("Falha ao consultar pessoas para o MCP")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar as pessoas.",
        ) from None

    response.headers["Cache-Control"] = "no-store"
    return pessoas


@app.get(
    "/pessoas/{pessoa_id}",
    response_model=Pessoa,
    dependencies=[Depends(exigir_sessao)],
)
def consultar_pessoa(pessoa_id: int):
    if pessoa_id < 1:
        raise HTTPException(status_code=422, detail="O id deve ser positivo.")

    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT id, nome, telefone
                    FROM public.pessoas
                    WHERE id = %s
                    """,
                    (pessoa_id,),
                )
                pessoa = cursor.fetchone()
    except psycopg.Error:
        logger.error("Falha ao consultar pessoa no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar a pessoa.",
        ) from None

    if pessoa is None:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")

    return pessoa


@app.post(
    "/pessoas",
    response_model=Pessoa,
    status_code=201,
    dependencies=[Depends(exigir_sessao)],
)
def cadastrar_pessoa(dados: PessoaEntrada):
    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO public.pessoas (nome, telefone)
                    VALUES (%s, %s)
                    RETURNING id, nome, telefone
                    """,
                    (dados.nome, dados.telefone),
                )
                return cursor.fetchone()
    except psycopg.Error:
        logger.error("Falha ao cadastrar pessoa no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível cadastrar a pessoa.",
        ) from None


@app.put(
    "/pessoas/{pessoa_id}",
    response_model=Pessoa,
    dependencies=[Depends(exigir_sessao)],
)
def atualizar_pessoa(pessoa_id: int, dados: PessoaEntrada):
    if pessoa_id < 1:
        raise HTTPException(status_code=422, detail="O id deve ser positivo.")

    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE public.pessoas
                    SET nome = %s, telefone = %s
                    WHERE id = %s
                    RETURNING id, nome, telefone
                    """,
                    (dados.nome, dados.telefone, pessoa_id),
                )
                pessoa = cursor.fetchone()
    except psycopg.Error:
        logger.error("Falha ao editar pessoa no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível editar a pessoa.",
        ) from None

    if pessoa is None:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")

    return pessoa


@app.delete(
    "/pessoas/{pessoa_id}",
    response_model=Pessoa,
    dependencies=[Depends(exigir_sessao)],
)
def excluir_registro(pessoa_id: int):
    if pessoa_id < 1:
        raise HTTPException(status_code=422, detail="O id deve ser positivo.")

    try:
        with conectar() as conexao:
            with conexao.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    DELETE FROM public.pessoas
                    WHERE id = %s
                    RETURNING id, nome, telefone
                    """,
                    (pessoa_id,),
                )
                pessoa = cursor.fetchone()
    except psycopg.Error:
        logger.error("Falha ao excluir pessoa no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível excluir a pessoa.",
        ) from None

    if pessoa is None:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")

    return pessoa