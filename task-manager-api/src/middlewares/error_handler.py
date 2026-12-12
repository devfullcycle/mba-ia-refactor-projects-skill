import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {
    400: "Requisição inválida",
    404: "Recurso não encontrado",
    405: "Método não permitido",
    415: "Content-Type deve ser application/json",
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def tratar_erro_de_dominio(erro):
        return jsonify({"error": erro.mensagem}), erro.status

    @app.errorhandler(HTTPException)
    def tratar_erro_http(erro):
        resposta = jsonify({"error": MENSAGENS_HTTP.get(erro.code, erro.name)})
        resposta.status_code = erro.code
        if erro.code == 405 and erro.valid_methods:
            resposta.headers["Allow"] = ", ".join(sorted(erro.valid_methods))
        return resposta

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(_erro):
        logger.exception("Erro não tratado")
        return jsonify({"error": "Erro interno do servidor"}), 500
