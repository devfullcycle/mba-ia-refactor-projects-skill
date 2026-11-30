import logging
from flask import jsonify, request
from config.settings import Config
from middlewares.error_handler import NotFoundError, ValidationError
from models.pedido_model import PedidoModel
from .validators import validar_payload_pedido

logger = logging.getLogger(__name__)


class PedidoController:
    @staticmethod
    def criar_pedido():
        usuario_id, itens = validar_payload_pedido(request.get_json(silent=True))

        resultado = PedidoModel.criar(usuario_id, itens)
        if "erro" in resultado:
            raise ValidationError(resultado["erro"])

        logger.info("Pedido %s criado para usuario %s", resultado["pedido_id"], usuario_id)
        return jsonify({
            "dados": resultado,
            "sucesso": True,
            "mensagem": "Pedido criado com sucesso"
        }), 201

    @staticmethod
    def listar_todos_pedidos():
        pedidos = PedidoModel.listar_todos()
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    @staticmethod
    def listar_pedidos_usuario(usuario_id):
        pedidos = PedidoModel.listar_por_usuario(usuario_id)
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    @staticmethod
    def atualizar_status_pedido(pedido_id):
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict) or not dados:
            raise ValidationError("Dados inválidos")

        novo_status = dados.get("status", "")
        if novo_status not in Config.VALID_ORDER_STATUSES:
            raise ValidationError("Status inválido")

        atualizado = PedidoModel.atualizar_status(pedido_id, novo_status)
        if not atualizado:
            raise NotFoundError("Pedido não encontrado")

        logger.info("Status do pedido %s alterado para %s", pedido_id, novo_status)
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
