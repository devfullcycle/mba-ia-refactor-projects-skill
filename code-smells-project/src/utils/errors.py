"""Exceções de domínio. O middleware error_handler as converte em resposta HTTP."""


class AppError(Exception):
    status = 500

    def __init__(self, mensagem, detalhes=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes


class ValidationError(AppError):
    status = 400


class BusinessRuleError(AppError):
    status = 400  # status que a API já usava para regras de negócio


class UnauthorizedError(AppError):
    status = 401


class NotFoundError(AppError):
    status = 404


class ConflictError(AppError):
    status = 409


class IntegridadeError(Exception):
    """Escrita recusada por uma restrição do banco. O service decide o que isso significa."""
