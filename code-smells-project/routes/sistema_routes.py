from flask import Blueprint


def criar_rotas(controller):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return controller.inicio()

    @bp.get("/health")
    def health_check():
        return controller.saude()

    return bp
