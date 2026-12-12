from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from src.utils.errors import ConflictError

db = SQLAlchemy()


def _ativar_foreign_keys(conexao, _registro):
    conexao.execute("PRAGMA foreign_keys = ON")


def init_app(app):
    import src.models  # noqa: F401  registra as tabelas antes do create_all

    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == "sqlite":
            event.listen(db.engine, "connect", _ativar_foreign_keys)
        db.create_all()


@contextmanager
def transacao():
    """Confirma as escritas do caso de uso ou desfaz todas em caso de erro."""
    try:
        yield
        db.session.commit()
    except IntegrityError as erro:
        db.session.rollback()
        raise ConflictError("Conflito com dados existentes") from erro
    except Exception:
        db.session.rollback()
        raise
