from flask import Blueprint

from routes.corpo_json import ler_json


def criar_rotas(controller):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    def criar_pedido():
        return controller.criar(ler_json())

    @bp.get("/pedidos")
    def listar_pedidos():
        return controller.listar()

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    def listar_pedidos_usuario(usuario_id):
        return controller.listar(usuario_id)

    @bp.put("/pedidos/<int:pedido_id>/status")
    def atualizar_status_pedido(pedido_id):
        return controller.atualizar_status(pedido_id, ler_json())

    return bp
