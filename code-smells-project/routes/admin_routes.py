from flask import Blueprint

from middlewares.admin_auth import exige_admin
from routes.corpo_json import ler_json_admin


def criar_rotas(controller):
    bp = Blueprint("admin", __name__, url_prefix="/admin")

    @bp.post("/reset-db")
    @exige_admin
    def reset_database():
        return controller.resetar_banco()

    @bp.post("/query")
    @exige_admin
    def executar_query():
        return controller.executar_query(ler_json_admin())

    return bp
