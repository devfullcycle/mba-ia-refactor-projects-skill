from datetime import datetime, timezone

VALID_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
FINISHED_STATUSES = ('done', 'cancelled')
VALID_ROLES = ('user', 'admin', 'manager')
MAX_TITLE_LENGTH = 200
MIN_TITLE_LENGTH = 3
MIN_PASSWORD_LENGTH = 4
MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_LIMIT = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
DEFAULT_COLOR = '#000000'
RECENT_ACTIVITY_DAYS = 7


def utc_now():
    """Data UTC sem fuso, no mesmo formato já gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)
