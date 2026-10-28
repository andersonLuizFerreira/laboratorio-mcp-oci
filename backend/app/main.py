import logging

import psycopg
from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from pydantic import BaseModel

from app.db import conectar

app = FastAPI(title="Laboratório MCP")
logger = logging.getLogger(__name__)


class Pessoa(BaseModel):
    id: int
    nome: str
    telefone: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/pessoas", response_model=list[Pessoa])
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


from pydantic import ConfigDict, Field


class PessoaEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    nome: str = Field(min_length=1, max_length=150)
    telefone: str = Field(min_length=1, max_length=30)


@app.post("/pessoas", response_model=Pessoa, status_code=201)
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
                pessoa = cursor.fetchone()
        return pessoa
    except psycopg.Error:
        logger.error("Falha ao cadastrar pessoa no banco")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível cadastrar a pessoa.",
        ) from None
