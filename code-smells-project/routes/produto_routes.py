from flask import Blueprint, request

from routes.corpo_json import ler_json


def criar_rotas(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return controller.listar()

    @bp.get("/produtos/busca")
    def buscar_produtos():
        filtros = request.args
        return controller.buscar(
            filtros.get("q", ""), filtros.get("categoria"), filtros.get("preco_min"), filtros.get("preco_max")
        )

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return controller.buscar_por_id(produto_id)

    @bp.post("/produtos")
    def criar_produto():
        return controller.criar(ler_json())

    @bp.put("/produtos/<int:produto_id>")
    def atualizar_produto(produto_id):
        return controller.atualizar(produto_id, ler_json())

    @bp.delete("/produtos/<int:produto_id>")
    def deletar_produto(produto_id):
        return controller.deletar(produto_id)

    return bp
