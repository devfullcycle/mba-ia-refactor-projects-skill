from src.controllers.schemas import STATUS_INVALIDO, PedidoSchema, StatusPedidoSchema, obter_paginacao, validar


class PedidoController:
    def __init__(self, service):
        self._service = service

    def listar(self, parametros):
        return self._service.listar(obter_paginacao(parametros))

    def listar_do_usuario(self, usuario_id, parametros):
        return self._service.listar_do_usuario(usuario_id, obter_paginacao(parametros))

    def criar(self, corpo):
        dados = validar(PedidoSchema(), corpo)
        return self._service.criar(dados["usuario_id"], dados["itens"])

    def atualizar_status(self, pedido_id, corpo):
        dados = validar(StatusPedidoSchema(), corpo, STATUS_INVALIDO)
        self._service.atualizar_status(pedido_id, dados["status"])
