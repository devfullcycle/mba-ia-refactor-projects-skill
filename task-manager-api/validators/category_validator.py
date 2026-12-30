import re

from models.category import DEFAULT_COLOR
from utils.errors import ValidationError
from validators.common import require_object, validate_description, validate_name

COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')


def _validate_color(value):
    if value is None:
        return None
    if not isinstance(value, str) or not COLOR_PATTERN.fullmatch(value):
        raise ValidationError('Cor inválida. Use #RRGGBB')
    return value


def validate_new_category(body):
    data = require_object(body)
    return {
        'name': validate_name(data.get('name')),
        'description': validate_description(data.get('description', '')),
        'color': _validate_color(data.get('color', DEFAULT_COLOR)),
    }


UPDATE_VALIDATORS = {
    'name': validate_name,
    'description': validate_description,
    'color': _validate_color,
}


def validate_category_changes(body):
    data = require_object(body, allow_empty=True)
    return {
        field: validate(data[field])
        for field, validate in UPDATE_VALIDATORS.items()
        if field in data
    }
