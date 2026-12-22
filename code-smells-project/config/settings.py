"""Único ponto que lê variáveis de ambiente."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)

HOST = "0.0.0.0"
PORTA = 5000
BANCO_PADRAO = "loja.db"


def _ler_secret_key():
    valor = os.environ.get("SECRET_KEY")
    if not valor:
        logger.warning("SECRET_KEY não definida; usando valor aleatório para este processo")
        valor = secrets.token_hex(32)
    return valor


class Settings:
    def __init__(self):
        self.secret_key = _ler_secret_key()
        self.admin_token = os.environ.get("ADMIN_TOKEN", "")
        self.debug = os.environ.get("APP_DEBUG", "").lower() in ("1", "true")
        self.database_path = os.environ.get("DATABASE_PATH") or BANCO_PADRAO
        if not self.admin_token:
            logger.warning("ADMIN_TOKEN não definido; as rotas /admin respondem 403")
