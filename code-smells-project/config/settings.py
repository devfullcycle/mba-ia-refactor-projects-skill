import os
import secrets


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")
    DB_PATH = os.getenv("DB_PATH", "loja.db")
    PORT = int(os.getenv("PORT", "5000"))
    HOST = os.getenv("HOST", "0.0.0.0")

    # Segurança administrativa (sem default para token; reset desabilitado por padrão)
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")
    ENABLE_ADMIN_RESET = os.getenv("ENABLE_ADMIN_RESET", "false").lower() in ("true", "1", "yes")

    # Credenciais opcionais de seed (sem senhas triviais hardcoded)
    SEED_ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD")
    SEED_DEFAULT_PASSWORD = os.getenv("SEED_DEFAULT_PASSWORD")

    # Constantes da aplicação e domínio
    APP_VERSION = "1.0.0"

    DEFAULT_CATEGORY = "geral"
    VALID_CATEGORIES = [
        "informatica",
        "moveis",
        "vestuario",
        "geral",
        "eletronicos",
        "livros"
    ]
    PRODUCT_NAME_MIN_LENGTH = 2
    PRODUCT_NAME_MAX_LENGTH = 200

    ORDER_STATUS_PENDING = "pendente"
    ORDER_STATUS_APPROVED = "aprovado"
    ORDER_STATUS_SHIPPED = "enviado"
    ORDER_STATUS_DELIVERED = "entregue"
    ORDER_STATUS_CANCELLED = "cancelado"
    VALID_ORDER_STATUSES = [
        ORDER_STATUS_PENDING,
        ORDER_STATUS_APPROVED,
        ORDER_STATUS_SHIPPED,
        ORDER_STATUS_DELIVERED,
        ORDER_STATUS_CANCELLED
    ]

    DEFAULT_USER_ROLE = "cliente"
    VALID_USER_ROLES = [
        "cliente",
        "admin"
    ]

    # Regras de negócio: faixas de desconto por faturamento
    DISCOUNT_TIERS = [
        (10000.0, 0.10),
        (5000.0, 0.05),
        (1000.0, 0.02)
    ]
