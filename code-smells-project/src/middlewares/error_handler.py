import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.errors import (
    AcessoNegado,
    Conflito,
    DadosInvalidos,
    ErroDaAplicacao,
    NaoAutenticado,
    NaoEncontrado,
)

logger = logging.getLogger(__name__)

STATUS_POR_ERRO = {
    DadosInvalidos: 400,
    NaoAutenticado: 401,
    AcessoNegado: 403,
    NaoEncontrado: 404,
    Conflito: 409,
}


def registrar_error_handlers(app):
    @app.errorhandler(ErroDaAplicacao)
    def tratar_erro_da_aplicacao(erro):
        return jsonify({"erro": erro.mensagem, **erro.campos_extras}), STATUS_POR_ERRO[type(erro)]

    @app.errorhandler(HTTPException)
    def tratar_erro_http(erro):
        # Parte da resposta original para manter cabeçalhos como Allow.
        resposta = erro.get_response()
        resposta.data = jsonify({"erro": erro.description}).data
        resposta.content_type = "application/json"
        return resposta

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(_erro):
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
