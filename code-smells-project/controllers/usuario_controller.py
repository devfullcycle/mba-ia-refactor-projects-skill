from flask import jsonify, request
from middlewares.error_handler import NotFoundError, ValidationError
from models.usuario_model import UsuarioModel
from .validators import validar_payload_usuario


class UsuarioController:
    @staticmethod
    def listar_usuarios():
        usuarios = UsuarioModel.listar_todos()
        return jsonify({"dados": usuarios, "sucesso": True}), 200

    @staticmethod
    def buscar_usuario(id):
        usuario = UsuarioModel.buscar_por_id(id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return jsonify({"dados": usuario, "sucesso": True}), 200

    @staticmethod
    def criar_usuario():
        dados = validar_payload_usuario(request.get_json(silent=True))
        user_id = UsuarioModel.criar(
            dados["nome"],
            dados["email"],
            dados["senha"],
            dados["tipo"]
        )
        return jsonify({"dados": {"id": user_id}, "sucesso": True}), 201

    @staticmethod
    def login():
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict) or not dados:
            raise ValidationError("Dados inválidos")

        email = str(dados.get("email", "")).strip().lower()
        senha = str(dados.get("senha", "")).strip()

        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")

        usuario = UsuarioModel.autenticar(email, senha)
        if usuario:
            return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200

        return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
