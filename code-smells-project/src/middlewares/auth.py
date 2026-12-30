from functools import wraps

from flask import g, request

PREFIXO_BEARER = "Bearer "


class AuthMiddleware:
    def __init__(self, auth_service):
        self._auth = auth_service

    def exigir_login(self, handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            self._identificar()
            return handler(*args, **kwargs)

        return wrapper

    def exigir_admin(self, handler):
        @wraps(handler)
        def wrapper(*args, **kwargs):
            self._identificar()
            self._auth.exigir_admin(g.usuario)
            return handler(*args, **kwargs)

        return wrapper

    def _identificar(self):
        token = request.headers.get("Authorization", "").removeprefix(PREFIXO_BEARER)
        g.usuario = self._auth.identificar(token)
