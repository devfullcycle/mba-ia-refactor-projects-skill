from flask import g, jsonify, request

from src.validators.pedido_validator import validar_pedido, validar_status


class PedidoController:
    def __init__(self, pedido_model, pedido_service, auth_service):
        self._pedidos = pedido_model
        self._pedido_service = pedido_service
        self._auth = auth_service

    def criar(self):
        pedido = validar_pedido(request.get_json())
        self._auth.exigir_proprio_ou_admin(g.usuario, pedido["usuario_id"])
        resultado = self._pedido_service.criar(**pedido)
        return jsonify({
            "dados": resultado,
            "sucesso": True,
            "mensagem": "Pedido criado com sucesso",
        }), 201

    def listar(self):
        return jsonify({"dados": self._pedidos.listar(), "sucesso": True}), 200

    def listar_por_usuario(self, usuario_id):
        self._auth.exigir_proprio_ou_admin(g.usuario, usuario_id)
        return jsonify({"dados": self._pedidos.listar_por_usuario(usuario_id), "sucesso": True}), 200

    def atualizar_status(self, pedido_id):
        self._pedido_service.atualizar_status(pedido_id, validar_status(request.get_json()))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
