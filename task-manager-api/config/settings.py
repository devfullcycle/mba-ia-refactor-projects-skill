"""Único ponto de leitura das variáveis de ambiente."""
import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'
DEFAULT_DATABASE_URI = 'sqlite:///tasks.db'


@dataclass(frozen=True)
class Settings:
    secret_key: str
    debug: bool = False
    database_uri: str = DEFAULT_DATABASE_URI

    @classmethod
    def from_env(cls):
        load_dotenv(ENV_FILE)
        secret_key = os.environ.get('SECRET_KEY')
        if not secret_key:
            logger.warning('SECRET_KEY não definida; usando valor aleatório temporário')
            secret_key = secrets.token_hex(32)
        return cls(
            secret_key=secret_key,
            debug=os.environ.get('APP_DEBUG', '').lower() in ('1', 'true'),
        )

    def to_flask_config(self):
        return {
            'SECRET_KEY': self.secret_key,
            'DEBUG': self.debug,
            'SQLALCHEMY_DATABASE_URI': self.database_uri,
            # Impede que valores das consultas (como hashes) apareçam nos erros do log.
            'SQLALCHEMY_ENGINE_OPTIONS': {'hide_parameters': True},
        }
