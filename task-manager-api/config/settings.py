import logging
import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Carregar variáveis de ambiente do .env localizado na raiz do projeto
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

_EPHEMERAL_DEV_SECRET = secrets.token_hex(32)


def _parse_int_env(var_name: str, default: int) -> int:
    raw_value = os.getenv(var_name)
    if raw_value is None or raw_value == '':
        return default
    try:
        return int(raw_value)
    except ValueError as exc:
        raise ValueError(f"Variável de ambiente {var_name} deve ser um número inteiro válido.") from exc


class Config:
    FLASK_ENV = os.getenv('FLASK_ENV', 'development').strip().lower()
    DEBUG = os.getenv('FLASK_DEBUG', 'False').strip().lower() in ('true', '1', 't', 'yes')

    _RAW_SECRET_KEY = os.getenv('SECRET_KEY', '').strip()
    SECRET_KEY = _RAW_SECRET_KEY or (_EPHEMERAL_DEV_SECRET if FLASK_ENV != 'production' else '')

    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///tasks.db').strip()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configurações de Servidor
    PORT = _parse_int_env('PORT', 5000)
    HOST = os.getenv('HOST', '0.0.0.0').strip()

    # Configurações de SMTP / Email
    SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com').strip()
    SMTP_PORT = _parse_int_env('SMTP_PORT', 587)
    SMTP_USER = os.getenv('SMTP_USER', '').strip()
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')

    @classmethod
    def validate(cls) -> None:
        """Valida variáveis de ambiente obrigatórias e faixas válidas antes do boot."""
        env = getattr(cls, 'FLASK_ENV', 'development')
        secret_key = getattr(cls, 'SECRET_KEY', '')
        raw_secret = getattr(cls, '_RAW_SECRET_KEY', secret_key)

        if env == 'production':
            if not raw_secret or len(raw_secret) < 16:
                raise ValueError(
                    "SECRET_KEY deve ser definida via variável de ambiente com pelo menos 16 caracteres em produção."
                )
        elif not secret_key:
            raise ValueError("SECRET_KEY não pode ser vazia.")
        elif not raw_secret:
            logger.warning(
                "SECRET_KEY não definida no ambiente; utilizando chave efêmera gerada para desenvolvimento local."
            )

        db_uri = getattr(cls, 'SQLALCHEMY_DATABASE_URI', '')
        if not db_uri:
            raise ValueError("DATABASE_URL / SQLALCHEMY_DATABASE_URI não pode ser vazia.")

        port = getattr(cls, 'PORT', 5000)
        if not isinstance(port, int) or not (1 <= port <= 65535):
            raise ValueError("PORT deve estar entre 1 e 65535.")

        smtp_port = getattr(cls, 'SMTP_PORT', 587)
        if not isinstance(smtp_port, int) or not (1 <= smtp_port <= 65535):
            raise ValueError("SMTP_PORT deve estar entre 1 e 65535.")


def get_config():
    return Config
