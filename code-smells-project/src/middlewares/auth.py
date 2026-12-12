import hmac
from functools import wraps

from flask import current_app, request

from src.utils.errors import UnauthorizedError

PREFIXO_BEARER = "bearer "


def _token_da_requisicao():
    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.lower().startswith(PREFIXO_BEARER):
        return ""
    return cabecalho[len(PREFIXO_BEARER):].strip()


def admin_required(funcao):
    """Exige Authorization: Bearer <ADMIN_TOKEN>. Sem ADMIN_TOKEN configurado, recusa sempre."""

    @wraps(funcao)
    def protegida(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN")
        recebido = _token_da_requisicao()
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise UnauthorizedError("Token de administrador ausente ou inválido")
        return funcao(*args, **kwargs)

    return protegida
