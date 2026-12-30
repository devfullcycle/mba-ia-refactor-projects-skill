import logging

from flask import jsonify, request

from src.errors import NaoAutenticado
from src.validators.usuario_validator import validar_login
from src.views.serializers import serializar_login

logger = logging.getLogger(__name__)


class AuthController:
    def __init__(self, auth_service):
        self._auth = auth_service

    def login(self):
        usuario = self._auth.autenticar(**validar_login(request.get_json()))
        if usuario is None:
            logger.warning("Login falhou")
            raise NaoAutenticado("Email ou senha inválidos", sucesso=False)
        logger.info("Login bem-sucedido: usuario_id=%s", usuario["id"])
        return jsonify({
            "dados": serializar_login(usuario),
            "token": self._auth.gerar_token(usuario),
            "sucesso": True,
            "mensagem": "Login OK",
        }), 200
