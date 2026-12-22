"""Validação dos campos recebidos. As mensagens fazem parte do contrato da API."""
import re
from datetime import datetime

from utils.errors import ValidationError
from utils.helpers import (
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PASSWORD_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    VALID_ROLES,
    VALID_STATUSES,
)

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
DATE_FORMAT = '%Y-%m-%d'


def require(value, message):
    if not value:
        raise ValidationError(message)
    return value


def validate_title(title):
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return status


def validate_priority(priority):
    if priority < MIN_PRIORITY or priority > MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return priority


def parse_due_date(value, error_message):
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError) as error:
        raise ValidationError(error_message) from error


def join_tags(tags):
    return ','.join(tags) if isinstance(tags, list) else tags


def validate_email(email):
    if not EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')
    return email


def validate_password(password, error_message):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(error_message)
    return password


def validate_role(role):
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return role
