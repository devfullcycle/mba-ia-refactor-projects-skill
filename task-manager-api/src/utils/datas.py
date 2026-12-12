from datetime import datetime, timezone


def utc_agora():
    """UTC sem tzinfo, para manter o formato das colunas DateTime e das respostas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
