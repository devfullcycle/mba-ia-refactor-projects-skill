import logging
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


@event.listens_for(Engine, 'connect')
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    """Ativa integridade referencial nativa (PRAGMA foreign_keys=ON) em conexões SQLite."""
    module_name = dbapi_connection.__class__.__module__
    if 'sqlite3' in module_name or 'pysqlite' in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


def check_connection() -> bool:
    """Executa verificação atômica de conectividade com o banco de dados (SELECT 1)."""
    try:
        result = db.session.execute(text('SELECT 1')).scalar()
        return result == 1
    except SQLAlchemyError as exc:
        logger.error("Falha na verificação de conectividade com o banco de dados: %s", exc, exc_info=True)
        return False
