import logging

from flask import jsonify, request
from werkzeug.exceptions import HTTPException, InternalServerError

from errors import CredencialInvalida, EntradaInvalida, ErroDeNegocio, NaoEncontrado

STATUS_POR_ERRO = {EntradaInvalida: 400, CredencialInvalida: 401, NaoEncontrado: 404}
ERRO_INTERNO = {"erro": "Erro interno do servidor"}

logger = logging.getLogger(__name__)


def registrar_erros(app):
    @app.errorhandler(ErroDeNegocio)
    def erro_de_negocio(erro):
        corpo = {"erro": erro.mensagem}
        if erro.informa_sucesso:
            corpo["sucesso"] = False
        return jsonify(corpo), STATUS_POR_ERRO[type(erro)]

    @app.errorhandler(HTTPException)
    def erro_do_framework(erro):
        if isinstance(erro, InternalServerError):  # falha já registrada pelo Flask, como ao serializar
            return jsonify(ERRO_INTERNO), 500
        return erro  # rota inexistente e método não permitido mantêm a página padrão

    @app.errorhandler(Exception)
    def erro_inesperado(_erro):
        logger.exception("erro inesperado em %s %s", request.method, request.path)
        return jsonify(ERRO_INTERNO), 500
