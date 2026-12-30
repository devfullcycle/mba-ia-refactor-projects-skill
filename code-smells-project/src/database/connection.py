import sqlite3
from contextlib import contextmanager

from flask import g


class Database:
    """Entrega uma conexão SQLite por contexto da aplicação (uma por requisição)."""

    def __init__(self, caminho):
        self._caminho = caminho

    def init_app(self, app):
        app.teardown_appcontext(self.fechar)

    def conexao(self):
        if "db" not in g:
            g.db = sqlite3.connect(self._caminho)
            g.db.row_factory = sqlite3.Row
        return g.db

    def fechar(self, _erro=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @contextmanager
    def transacao(self):
        """Reserva a escrita desde o início, para que leituras e escritas vejam o mesmo estado."""
        db = self.conexao()
        db.execute("BEGIN IMMEDIATE")
        with db:
            yield
