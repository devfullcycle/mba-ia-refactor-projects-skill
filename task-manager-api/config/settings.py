import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Tuple

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'
DEFAULT_DATABASE_URL = 'sqlite:///tasks.db'
DEFAULT_HOST = '127.0.0.1'
DEFAULT_PORT = 5000
TRUE_VALUES = ('1', 'true', 'yes', 'on')


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(repr=False)
    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    debug: bool = False
    cors_origins: Tuple[str, ...] = ()


def _read_secret_key():
    secret_key = os.getenv('SECRET_KEY')
    if secret_key:
        return secret_key
    logger.warning(
        'SECRET_KEY não definida: usando uma chave temporária. '
        'Os tokens deixam de valer quando a aplicação reinicia.'
    )
    return secrets.token_hex(32)


def _read_port():
    raw_port = os.getenv('PORT') or str(DEFAULT_PORT)
    if not raw_port.isdecimal():
        raise ValueError('PORT deve ser um número inteiro')
    return int(raw_port)


def load_settings():
    load_dotenv(ENV_FILE)
    origins = os.getenv('CORS_ORIGINS', '').split(',')
    return Settings(
        secret_key=_read_secret_key(),
        database_url=os.getenv('DATABASE_URL') or DEFAULT_DATABASE_URL,
        host=os.getenv('HOST') or DEFAULT_HOST,
        port=_read_port(),
        debug=os.getenv('DEBUG', '').strip().lower() in TRUE_VALUES,
        cors_origins=tuple(origin.strip() for origin in origins if origin.strip()),
    )
