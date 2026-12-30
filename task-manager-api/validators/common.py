from utils.errors import ValidationError

INVALID_BODY = 'Dados inválidos'


def require_object(body, allow_empty=False):
    if not isinstance(body, dict) or not (body or allow_empty):
        raise ValidationError(INVALID_BODY)
    return body


def is_blank(value):
    """Ausente, vazio ou texto só com espaços."""
    return not value or (isinstance(value, str) and not value.strip())


def validate_name(value):
    if is_blank(value):
        raise ValidationError('Nome é obrigatório')
    if not isinstance(value, str):
        raise ValidationError('Nome inválido')
    return value


def validate_description(value):
    if value is not None and not isinstance(value, str):
        raise ValidationError('Descrição inválida')
    return value
