import logging

from flask import g, jsonify, request

from src.errors import NaoEncontrado
from src.validators.usuario_validator import validar_cadastro
from src.views.serializers import serializar_usuario

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model, auth_service):
        self._usuarios = usuario_model
        self._auth = auth_service

    def listar(self):
        usuarios = [serializar_usuario(usuario) for usuario in self._usuarios.listar()]
        return jsonify({"dados": usuarios, "sucesso": True}), 200

    def detalhar(self, usuario_id):
        self._auth.exigir_proprio_ou_admin(g.usuario, usuario_id)
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado")
        return jsonify({"dados": serializar_usuario(usuario), "sucesso": True}), 200

    def criar(self):
        usuario_id = self._auth.cadastrar(**validar_cadastro(request.get_json()))
        logger.info("Usuário criado: id=%s", usuario_id)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201
