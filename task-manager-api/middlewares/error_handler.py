import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import (
    AppError,
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)

STATUS_BY_ERROR = {
    ValidationError: 400,
    AuthenticationError: 401,
    ForbiddenError: 403,
    NotFoundError: 404,
    ConflictError: 409,
}
HTTP_ERROR_MESSAGES = {
    400: 'Requisição inválida',
    404: 'Recurso não encontrado',
    405: 'Método não permitido',
    415: 'Content-Type deve ser application/json',
}


def register_error_handlers(app, rollback):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        rollback()
        return jsonify({'error': str(error)}), STATUS_BY_ERROR.get(type(error), 400)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # Redirecionamentos de rota também são HTTPException.
        if error.code is None or error.code < 400:
            return error
        response = error.get_response()
        response.data = app.json.dumps(
            {'error': HTTP_ERROR_MESSAGES.get(error.code, error.name)}
        )
        response.content_type = 'application/json'
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        rollback()
        logger.exception('Erro não tratado')
        return jsonify({'error': 'Erro interno'}), 500
