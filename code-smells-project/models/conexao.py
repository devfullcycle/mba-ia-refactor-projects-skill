"""Conexão SQLite por requisição e utilitários de acesso."""
import math
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

from errors import TipoInesperado

MAIOR_INTEIRO_SQLITE = 2**63 - 1


def conectar(caminho):
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    return conexao


def obter_conexao():
    if "conexao" not in g:
        g.conexao = conectar(current_app.config["DATABASE_PATH"])
    return g.conexao


def fechar_conexao(_erro=None):
    conexao = g.pop("conexao", None)
    if conexao is not None:
        conexao.close()


@contextmanager
def transacao(conexao):
    """Bloqueia a escrita desde o início; confirma no fim ou desfaz em qualquer falha."""
    conexao.execute("BEGIN IMMEDIATE")
    with conexao:
        yield conexao


def numero_sql(valor):
    """Converte para um número aceito pelo SQLite; recusa o que não é numérico ou finito."""
    if isinstance(valor, str):
        try:
            valor = int(valor)
        except ValueError:
            try:
                valor = float(valor)
            except ValueError:
                raise TipoInesperado("texto não numérico") from None
    if not isinstance(valor, (int, float)):
        raise TipoInesperado("número esperado")
    if isinstance(valor, float) and not math.isfinite(valor):
        raise TipoInesperado("número não finito")
    if abs(valor) > MAIOR_INTEIRO_SQLITE:
        return float(valor)
    return valor
