from flask import Blueprint


def criar_rotas(controller):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    def relatorio_vendas():
        return controller.vendas()

    return bp
