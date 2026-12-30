from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


@contextmanager
def transaction():
    """Confirma tudo ao final ou desfaz tudo em caso de erro."""
    try:
        yield db.session
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
