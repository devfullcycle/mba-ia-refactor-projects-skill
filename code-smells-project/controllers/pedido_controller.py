from controllers.validacao import validar_pedido, validar_status


class PedidoController:
    def __init__(self, pedidos, pedido_service):
        self._pedidos = pedidos
        self._pedido_service = pedido_service

    def criar(self, dados):
        resultado = self._pedido_service.criar(*validar_pedido(dados))
        return {"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}, 201

    def listar(self, usuario_id=None):
        return {"dados": self._pedidos.listar(usuario_id), "sucesso": True}, 200

    def atualizar_status(self, pedido_id, dados):
        self._pedido_service.atualizar_status(pedido_id, validar_status(dados))
        return {"sucesso": True, "mensagem": "Status atualizado"}, 200
