"""Única fonte de configuração da aplicação: lê variáveis de ambiente e define defaults de desenvolvimento."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _bool(nome, padrao=False):
    return os.getenv(nome, str(padrao)).strip().lower() in {"1", "true", "yes", "on"}


def _lista(nome, padrao=""):
    return [valor.strip() for valor in os.getenv(nome, padrao).split(",") if valor.strip()]


SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
DEBUG = _bool("DEBUG", False)
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5000"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "loja.db")
CORS_ORIGINS = _lista("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN") or None  # sem default: rotas protegidas respondem 401
SEED_USER_PASSWORD = os.getenv("SEED_USER_PASSWORD") or secrets.token_hex(16)  # usuários de exemplo
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
APP_ENV = os.getenv("APP_ENV", "producao")
