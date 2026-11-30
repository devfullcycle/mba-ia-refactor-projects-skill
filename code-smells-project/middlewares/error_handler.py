import logging
from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Exceção base para erros controlados de regras de negócio."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ValidationError(AppError):
    """Erro de validação de dados de entrada ou contrato de domínio."""

    def __init__(self, message):
        super().__init__(message, status_code=400)


class NotFoundError(AppError):
    """Erro quando um recurso de domínio não é encontrado."""

    def __init__(self, message):
        super().__init__(message, status_code=404)


class ConflictError(AppError):
    """Erro de conflito de estado ou unicidade (ex.: e-mail já cadastrado)."""

    def __init__(self, message):
        super().__init__(message, status_code=409)


def register_error_handlers(app):
    """Centraliza o tratamento de exceções e erros HTTP na aplicação."""

    @app.errorhandler(AppError)
    def handle_app_error(error):
        logger.warning("Erro de domínio (%s): %s", error.status_code, error.message)
        return jsonify({
            "erro": error.message,
            "sucesso": False
        }), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return jsonify({
            "erro": error.description,
            "codigo": error.code,
            "sucesso": False
        }), error.code

    @app.errorhandler(ValueError)
    def handle_value_error(error):
        logger.warning("Erro de validação: %s", error)
        return jsonify({
            "erro": str(error),
            "sucesso": False
        }), 400

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.exception("Exceção não tratada capturada pelo middleware global: %s", error)
        return jsonify({
            "erro": "Ocorreu um erro interno no servidor",
            "tipo": error.__class__.__name__,
            "sucesso": False
        }), 500
