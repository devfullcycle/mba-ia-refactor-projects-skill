import sqlite3

from src.models.usuario_model import Usuario
from src.utils.errors import IntegridadeError
from src.utils.paginacao import TUDO


class UsuarioRepository:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self, paginacao=TUDO):
        linhas = self._get_db().execute(
            "SELECT id, nome, email, senha_hash, tipo, criado_em FROM usuarios ORDER BY id LIMIT ? OFFSET ?",
            (paginacao.limite, paginacao.deslocamento),
        )
        return [Usuario(**linha) for linha in linhas]

    def buscar(self, usuario_id):
        linha = self._get_db().execute(
            "SELECT id, nome, email, senha_hash, tipo, criado_em FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return Usuario(**linha) if linha else None

    def buscar_por_email(self, email):
        linha = self._get_db().execute(
            "SELECT id, nome, email, senha_hash, tipo, criado_em FROM usuarios WHERE email = ?", (email,)
        ).fetchone()
        return Usuario(**linha) if linha else None

    def inserir(self, nome, email, senha_hash, tipo):
        try:
            cursor = self._get_db().execute(
                "INSERT INTO usuarios (nome, email, senha_hash, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            )
        except sqlite3.IntegrityError as erro:
            raise IntegridadeError from erro
        return cursor.lastrowid
