from functools import wraps

from flask import g, request

from utils.errors import AuthenticationError, ForbiddenError

TOKEN_PREFIX = 'Bearer '


class AuthMiddleware:
    def __init__(self, auth_service):
        self.auth_service = auth_service

    def _find_current_user(self):
        header = request.headers.get('Authorization', '')
        if not header.startswith(TOKEN_PREFIX):
            return None
        return self.auth_service.find_user_by_token(header[len(TOKEN_PREFIX):])

    def optional(self, handler):
        """Rota pública que se comporta de outra forma para quem envia um token válido."""
        @wraps(handler)
        def wrapper(*args, **kwargs):
            g.current_user = self._find_current_user()
            return handler(*args, **kwargs)
        return wrapper

    def require(self, handler, roles=None, allow_self=False):
        """Exige um token válido e, se roles for informado, um dos papéis.

        allow_self libera também o usuário cujo id está na URL (user_id).
        """
        @wraps(handler)
        def wrapper(*args, **kwargs):
            user = self._find_current_user()
            if user is None:
                raise AuthenticationError('Autenticação necessária')
            is_self = allow_self and kwargs.get('user_id') == user.id
            if roles is not None and user.role not in roles and not is_self:
                raise ForbiddenError('Acesso negado')
            g.current_user = user
            return handler(*args, **kwargs)
        return wrapper
