import re

from models.user import MIN_PASSWORD_LENGTH, ROLE_USER, VALID_ROLES
from utils.errors import AuthenticationError, ValidationError
from validators.common import require_object, validate_name

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')


def _validate_email(value):
    if not isinstance(value, str) or not EMAIL_PATTERN.match(value):
        raise ValidationError('Email inválido')
    return value


def _validate_password(value, short_message):
    if not isinstance(value, str):
        raise ValidationError('Senha inválida')
    if len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(short_message)
    return value


def _validate_role(value):
    if value not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return value


def _validate_active(value):
    if not isinstance(value, bool):
        raise ValidationError('Active deve ser verdadeiro ou falso')
    return value


def validate_new_user(body):
    data = require_object(body)
    name = validate_name(data.get('name'))
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')
    return {
        'name': name,
        'email': _validate_email(data['email']),
        'password': _validate_password(
            data['password'], f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres'
        ),
        'role': _validate_role(data.get('role', ROLE_USER)),
    }


def _validate_updated_password(value):
    return _validate_password(value, 'Senha muito curta')


UPDATE_VALIDATORS = {
    'name': validate_name,
    'email': _validate_email,
    'password': _validate_updated_password,
    'role': _validate_role,
    'active': _validate_active,
}


def validate_user_changes(body):
    data = require_object(body)
    return {
        field: validate(data[field])
        for field, validate in UPDATE_VALIDATORS.items()
        if field in data
    }


def validate_credentials(body):
    data = require_object(body)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if not isinstance(email, str) or not isinstance(password, str):
        raise AuthenticationError('Credenciais inválidas')
    return email, password
