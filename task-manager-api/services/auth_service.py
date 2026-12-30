import logging

from itsdangerous import BadData, URLSafeTimedSerializer

from utils.errors import AuthenticationError, ForbiddenError

logger = logging.getLogger(__name__)

TOKEN_SALT = 'auth'
TOKEN_MAX_AGE_SECONDS = 3600


class AuthService:
    def __init__(self, user_model, secret_key):
        self.user_model = user_model
        self.serializer = URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)

    def login(self, email, password):
        user = self.user_model.find_by_email(email)
        if not user or not user.check_password(password):
            raise AuthenticationError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')

        if user.has_legacy_password():
            user.set_password(password)
            user.save()
            logger.info('Hash de senha atualizado: user_id=%s', user.id)
        return user, self._create_token(user)

    def _create_token(self, user):
        # O SQLite pode reutilizar o id de um usuário removido; created_at distingue os dois.
        return self.serializer.dumps({'user_id': user.id, 'created_at': str(user.created_at)})

    def find_user_by_token(self, token):
        """Usuário ativo dono do token, ou None se o token não for válido."""
        try:
            payload = self.serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
        except BadData:
            return None
        user = self.user_model.find_by_id(payload['user_id'])
        if not user or not user.active or str(user.created_at) != payload['created_at']:
            return None
        return user
