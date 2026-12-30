from werkzeug.routing import IntegerConverter

INTEIRO_MAXIMO_SQLITE = 2**63 - 1


class IdConverter(IntegerConverter):
    """Limita o id ao maior inteiro do SQLite, para que ids enormes sejam apenas não encontrados."""

    def to_python(self, value):
        return min(super().to_python(value), INTEIRO_MAXIMO_SQLITE)
