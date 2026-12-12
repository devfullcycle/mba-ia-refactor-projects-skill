import bcrypt

from src.utils.errors import ForbiddenError, UnauthorizedError


class AuthService:
    def __init__(self, users):
        self._users = users

    def login(self, email, senha):
        user = self._users.buscar_por_email(email)
        if user is None or not self.verificar_senha(senha, user.password):
            raise UnauthorizedError("Credenciais inválidas")
        if not user.active:
            raise ForbiddenError("Usuário inativo")
        return user

    def obter_usuario_ativo(self, user_id):
        """Dono de um token válido; recusa contas excluídas ou desativadas após o login."""
        user = self._users.buscar(user_id)
        if user is None or not user.active:
            raise UnauthorizedError("Token inválido ou expirado")
        return user

    @staticmethod
    def gerar_hash(senha):
        return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verificar_senha(senha, senha_hash):
        try:
            return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
        except ValueError:  # senha acima do limite do bcrypt ou hash em outro formato
            return False
