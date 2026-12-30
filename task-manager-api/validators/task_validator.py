from datetime import datetime

from models.task import (
    DEFAULT_PRIORITY,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    STATUS_PENDING,
    VALID_STATUSES,
)
from utils.errors import ValidationError
from validators.common import is_blank, require_object, validate_description

DATE_FORMAT = '%Y-%m-%d'
MAX_DATABASE_INTEGER = 2 ** 63 - 1


def _validate_title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if is_blank(value) or len(value) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def _validate_status(value):
    if value not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return value


def _validate_priority(value):
    # type() e não isinstance(): True também é um int.
    if type(value) is not int or not MIN_PRIORITY <= value <= MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return value


def _validate_reference(value, message):
    if value is None:
        return None
    if type(value) is not int or not 0 < value <= MAX_DATABASE_INTEGER:
        raise ValidationError(message)
    return value


def _validate_user_id(value):
    return _validate_reference(value, 'Usuário inválido')


def _validate_category_id(value):
    return _validate_reference(value, 'Categoria inválida')


def _validate_due_date(value, message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError) as error:
        raise ValidationError(message) from error


def _validate_tags(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return ','.join(value)
    raise ValidationError('Tags inválidas')


def validate_new_task(body):
    data = require_object(body)
    if is_blank(data.get('title')):
        raise ValidationError('Título é obrigatório')
    return {
        'title': _validate_title(data['title']),
        'description': validate_description(data.get('description', '')),
        'status': _validate_status(data.get('status', STATUS_PENDING)),
        'priority': _validate_priority(data.get('priority', DEFAULT_PRIORITY)),
        'user_id': _validate_user_id(data.get('user_id')),
        'category_id': _validate_category_id(data.get('category_id')),
        'due_date': _validate_due_date(
            data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'
        ),
        'tags': _validate_tags(data.get('tags')),
    }


def _validate_updated_due_date(value):
    return _validate_due_date(value, 'Formato de data inválido')


UPDATE_VALIDATORS = {
    'title': _validate_title,
    'description': validate_description,
    'status': _validate_status,
    'priority': _validate_priority,
    'user_id': _validate_user_id,
    'category_id': _validate_category_id,
    'due_date': _validate_updated_due_date,
    'tags': _validate_tags,
}


def validate_task_changes(body):
    data = require_object(body)
    return {
        field: validate(data[field])
        for field, validate in UPDATE_VALIDATORS.items()
        if field in data
    }


def _parse_filter(value, message):
    if not value:
        return None
    try:
        number = int(value)
    except ValueError as error:
        raise ValidationError(message) from error
    if abs(number) > MAX_DATABASE_INTEGER:
        raise ValidationError(message)
    return number


def validate_task_search(args):
    return {
        'text': args.get('q'),
        'status': args.get('status'),
        'priority': _parse_filter(args.get('priority'), 'Prioridade inválida'),
        'user_id': _parse_filter(args.get('user_id'), 'Usuário inválido'),
    }
