from flask import Blueprint

from routes.corpo_json import ler_json


def criar_rotas(controller):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    def listar_usuarios():
        return controller.listar()

    @bp.get("/usuarios/<int:usuario_id>")
    def buscar_usuario(usuario_id):
        return controller.buscar_por_id(usuario_id)

    @bp.post("/usuarios")
    def criar_usuario():
        return controller.criar(ler_json())

    @bp.post("/login")
    def login():
        return controller.login(ler_json())

    return bp
