import hmac
from functools import wraps

from flask import current_app, jsonify, request


def exige_admin(rota):
    """Libera a rota só com X-Admin-Token igual a ADMIN_TOKEN; sem token configurado, nega sempre."""

    @wraps(rota)
    def protegida(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"].encode()
        recebido = request.headers.get("X-Admin-Token", "").encode()
        if not esperado or not hmac.compare_digest(recebido, esperado):
            return jsonify({"erro": "Acesso negado"}), 403
        return rota(*args, **kwargs)

    return protegida
