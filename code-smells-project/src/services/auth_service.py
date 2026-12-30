import hmac

from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from src.errors import AcessoNegado, Conflito, NaoAutenticado
from src.models.usuario_model import TIPO_ADMIN

VALIDADE_TOKEN_SEGUNDOS = 3600
# O scrypt, padrão do Werkzeug, não existe em todas as instalações do Python.
METODO_HASH = "pbkdf2:sha256"
PREFIXOS_HASH = ("pbkdf2:", "scrypt:")


def _senha_confere(senha_salva, senha):
    if senha_salva.startswith(PREFIXOS_HASH):
        return check_password_hash(senha_salva, senha)
    # Registro anterior à adoção de hash.
    return hmac.compare_digest(senha_salva.encode(), senha.encode())


class AuthService:
    def __init__(self, usuario_model, secret_key):
        self._usuarios = usuario_model
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth")

    def cadastrar(self, nome, email, senha):
        usuario_id = self._usuarios.criar(nome, email, self._gerar_hash(senha))
        if usuario_id is None:
            raise Conflito("Email já cadastrado")
        return usuario_id

    def autenticar(self, email, senha):
        """Retorna o usuário, ou None se as credenciais não conferem."""
        for usuario in self._usuarios.listar_credenciais(email):
            if _senha_confere(usuario["senha"] or "", senha):
                if not usuario["senha"].startswith(PREFIXOS_HASH):
                    self._usuarios.atualizar_senha(usuario["id"], self._gerar_hash(senha))
                return usuario
        return None

    def gerar_token(self, usuario):
        return self._serializer.dumps({"id": usuario["id"]})

    def identificar(self, token):
        """Busca o usuário no banco para respeitar exclusões e mudanças de papel."""
        try:
            dados = self._serializer.loads(token, max_age=VALIDADE_TOKEN_SEGUNDOS)
        except BadSignature:
            raise NaoAutenticado("Autenticação necessária") from None
        usuario = self._usuarios.buscar_por_id(dados["id"])
        if usuario is None:
            raise NaoAutenticado("Autenticação necessária")
        return usuario

    def exigir_admin(self, usuario):
        if usuario["tipo"] != TIPO_ADMIN:
            raise AcessoNegado("Acesso negado")

    def exigir_proprio_ou_admin(self, usuario, usuario_id):
        if usuario["id"] != usuario_id:
            self.exigir_admin(usuario)

    @staticmethod
    def _gerar_hash(senha):
        return generate_password_hash(senha, method=METODO_HASH)
