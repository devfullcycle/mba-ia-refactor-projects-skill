import logging

from flask import json, jsonify, request
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)

HTTP_MESSAGES = {
    400: 'Requisição inválida',
    404: 'Rota não encontrada',
    405: 'Método não permitido',
    415: 'Content-Type deve ser application/json',
}


def register_error_handlers(app):
    app.register_error_handler(AppError, _handle_app_error)
    app.register_error_handler(HTTPException, _handle_http_error)
    app.register_error_handler(Exception, _handle_unexpected_error)


def _handle_app_error(error):
    if error.status >= 500:
        _log_failure(error)
    return jsonify({'error': error.message}), error.status


def _handle_http_error(error):
    # Parte da resposta original para manter cabeçalhos como Allow, no status 405.
    response = error.get_response()
    message = HTTP_MESSAGES.get(error.code, 'Erro ao processar a requisição')
    response.data = json.dumps({'error': message})
    response.content_type = 'application/json'
    return response


def _handle_unexpected_error(error):
    _log_failure(error)
    return jsonify({'error': 'Erro interno'}), 500


def _log_failure(error):
    logger.error('falha em %s %s', request.method, request.path, exc_info=error)
