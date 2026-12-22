import logging

from controllers.validacao import validar_login, validar_usuario
from errors import CredencialInvalida, NaoEncontrado

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios):
        self._usuarios = usuarios

    def listar(self):
        return {"dados": self._usuarios.listar(), "sucesso": True}, 200

    def buscar_por_id(self, usuario_id):
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado")
        return {"dados": usuario, "sucesso": True}, 200

    def criar(self, dados):
        usuario_id = self._usuarios.criar(*validar_usuario(dados))
        logger.info("usuário criado id=%s", usuario_id)
        return {"dados": {"id": usuario_id}, "sucesso": True}, 201

    def login(self, dados):
        usuario = self._usuarios.autenticar(*validar_login(dados))
        if usuario is None:
            logger.warning("login recusado")
            raise CredencialInvalida("Email ou senha inválidos", informa_sucesso=True)
        logger.info("login aceito usuario=%s", usuario["id"])
        return {"dados": usuario, "sucesso": True, "mensagem": "Login OK"}, 200
