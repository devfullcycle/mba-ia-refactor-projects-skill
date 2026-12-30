class AppError(Exception):
    """Erro esperado, com mensagem segura para o cliente."""


class ValidationError(AppError):
    pass


class AuthenticationError(AppError):
    pass


class ForbiddenError(AppError):
    pass


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass
