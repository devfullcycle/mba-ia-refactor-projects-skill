import logging
import os
import secrets
from dataclasses import dataclass, field
from typing import List

logger = logging.getLogger(__name__)

VALORES_VERDADEIROS = ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(repr=False)
    debug: bool
    host: str
    port: int
    database_path: str
    cors_origins: List[str]


def _ler_porta(valor):
    try:
        return int(valor)
    except ValueError:
        raise ValueError(f"PORT deve ser um número inteiro, recebido: {valor!r}") from None


def _ler_secret_key(env):
    secret_key = env.get("SECRET_KEY")
    if secret_key:
        return secret_key
    logger.warning(
        "SECRET_KEY não definida: usando uma chave temporária. "
        "Os tokens deixam de valer quando o servidor reinicia."
    )
    return secrets.token_hex(32)


def carregar_settings(env=os.environ):
    """Lê a configuração do ambiente. Variável vazia equivale a não definida."""
    return Settings(
        secret_key=_ler_secret_key(env),
        debug=(env.get("DEBUG") or "").strip().lower() in VALORES_VERDADEIROS,
        host=env.get("HOST") or "127.0.0.1",
        port=_ler_porta(env.get("PORT") or "5000"),
        database_path=env.get("DATABASE_PATH") or "loja.db",
        cors_origins=[
            origem.strip() for origem in (env.get("CORS_ORIGINS") or "").split(",") if origem.strip()
        ],
    )
