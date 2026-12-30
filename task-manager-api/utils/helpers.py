from datetime import datetime, timezone


def utc_now():
    """Data atual em UTC, sem fuso, no formato já gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)
