import hmac
from functools import wraps
from flask import current_app, jsonify, request


def require_admin_token(view):
    """Guarda de acesso administrativo via header X-Admin-Token.

    Exige ADMIN_TOKEN definido no ambiente (sem default) e compara
    o token em tempo constante via hmac.compare_digest.
    """
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN")
        provided = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(provided, expected):
            return jsonify({"erro": "Não autorizado", "sucesso": False}), 401
        return view(*args, **kwargs)
    return wrapper
