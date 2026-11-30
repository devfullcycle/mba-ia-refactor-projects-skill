import re
from datetime import datetime

# Constantes de validação e domínio
VALID_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
VALID_ROLES = ('user', 'admin', 'manager')
MAX_TITLE_LENGTH = 200
MIN_TITLE_LENGTH = 3
MIN_PASSWORD_LENGTH = 4
PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
DEFAULT_COLOR = '#000000'


def calculate_percentage(part: int, total: int) -> float:
    if not total:
        return 0.0
    return round((part / total) * 100, 2)


def validate_email(email: str) -> bool:
    if not email:
        return False
    return bool(re.match(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$', email))


def sanitize_string(value):
    if value is None:
        return ''
    return str(value).strip()


def parse_date(date_string):
    if not date_string:
        return None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(str(date_string), fmt)
        except ValueError:
            continue
    return None


def is_valid_color(color) -> bool:
    return bool(color and isinstance(color, str) and re.match(r'^#[0-9a-fA-F]{6}$', color))
