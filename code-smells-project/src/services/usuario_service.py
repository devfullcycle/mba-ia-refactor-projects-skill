import logging

from src.models.usuario_model import TIPO_CLIENTE
from src.utils.errors import ConflictError, IntegridadeError, NotFoundError, UnauthorizedError
from src.utils.senhas import gerar_hash, verificar_senha

logger = logging.getLogger(__name__)


class UsuarioService:
    def __init__(self, usuarios, transacao):
        self._usuarios = usuarios
        self._transacao = transacao

    def listar(self, paginacao):
        return self._usuarios.listar(paginacao)

    def obter(self, usuario_id):
        usuario = self._usuarios.buscar(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def cadastrar(self, nome, email, senha):
        """O cadastro é público, por isso o tipo é sempre cliente."""
        senha_hash = gerar_hash(senha)
        try:
            with self._transacao():
                usuario_id = self._usuarios.inserir(nome, email, senha_hash, TIPO_CLIENTE)
        except IntegridadeError as erro:
            raise ConflictError("Email já cadastrado") from erro
        logger.info("Usuário %s criado", usuario_id)
        return usuario_id

    def autenticar(self, email, senha):
        usuario = self._usuarios.buscar_por_email(email)
        if usuario is None or not verificar_senha(senha, usuario.senha_hash):
            logger.warning("Tentativa de login recusada")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login do usuário %s", usuario.id)
        return usuario
