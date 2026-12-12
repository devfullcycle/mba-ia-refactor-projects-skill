"""Única leitura de variáveis de ambiente da aplicação (ver .env.example)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _bool(nome, padrao=False):
    return os.getenv(nome, str(padrao)).strip().lower() in {"1", "true", "yes", "on"}


def _lista(nome, padrao=""):
    return [valor.strip() for valor in os.getenv(nome, padrao).split(",") if valor.strip()]


SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")  # sem default: rotas administrativas ficam bloqueadas
SEED_USER_PASSWORD = os.getenv("SEED_USER_PASSWORD") or secrets.token_hex(16)  # usuários de exemplo
JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))

DEBUG = _bool("DEBUG")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
APP_VERSION = os.getenv("APP_VERSION", "1.0")
CORS_ORIGINS = _lista("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")

SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///tasks.db")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
