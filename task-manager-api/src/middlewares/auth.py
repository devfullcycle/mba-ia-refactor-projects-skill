"""Autenticação: JWT de login para usuários e token fixo para rotas administrativas."""
import hmac
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from src.utils.errors import UnauthorizedError

ALGORITMO = "HS256"
ERRO_TOKEN = "Token inválido ou expirado"


def gerar_token(user_id):
    agora = datetime.now(timezone.utc)
    validade = timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])
    claims = {"sub": str(user_id), "iat": agora, "exp": agora + validade}
    return jwt.encode(claims, current_app.config["SECRET_KEY"], algorithm=ALGORITMO)


def criar_login_required(obter_usuario_ativo):
    """Decorator que exige o JWT e deixa o usuário autenticado em g.usuario_atual."""

    def login_required(handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            g.usuario_atual = obter_usuario_ativo(_user_id_do_token())
            return handler(*args, **kwargs)

        return wrapper

    return login_required


def admin_required(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"]
        if not esperado or not hmac.compare_digest(_token_recebido().encode(), esperado.encode()):
            raise UnauthorizedError("Token de administrador ausente ou inválido")
        return handler(*args, **kwargs)

    return wrapper


def _token_recebido():
    esquema, _, token = request.headers.get("Authorization", "").partition(" ")
    return token.strip() if esquema.lower() == "bearer" else ""


def _user_id_do_token():
    try:
        claims = jwt.decode(
            _token_recebido(),
            current_app.config["SECRET_KEY"],
            algorithms=[ALGORITMO],
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as erro:
        raise UnauthorizedError(ERRO_TOKEN) from erro
