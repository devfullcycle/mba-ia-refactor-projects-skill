"""Converte exceções em respostas JSON no formato {"erro": ..., "sucesso": false}."""
import logging
from http import HTTPStatus

from flask import json, jsonify
from werkzeug.exceptions import HTTPException

from src.utils.errors import AppError

logger = logging.getLogger(__name__)

MENSAGENS_HTTP = {
    HTTPStatus.NOT_FOUND: "Recurso não encontrado",
    HTTPStatus.METHOD_NOT_ALLOWED: "Método não permitido",
}


def _corpo(mensagem, detalhes=None):
    corpo = {"erro": mensagem, "sucesso": False}
    if detalhes:
        corpo["detalhes"] = detalhes
    return corpo


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def erro_de_dominio(erro):
        return jsonify(_corpo(erro.mensagem, erro.detalhes)), erro.status

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        resposta = erro.get_response()  # preserva status e cabeçalhos (ex.: Allow, Location)
        if erro.code >= HTTPStatus.BAD_REQUEST:
            resposta.data = json.dumps(_corpo(MENSAGENS_HTTP.get(erro.code, erro.description)))
            resposta.content_type = "application/json"
        return resposta

    @app.errorhandler(Exception)
    def erro_inesperado(_erro):
        logger.exception("Erro não tratado")
        return jsonify(_corpo("Erro interno do servidor")), HTTPStatus.INTERNAL_SERVER_ERROR
