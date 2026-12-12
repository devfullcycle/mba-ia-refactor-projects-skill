from dataclasses import dataclass

SEM_LIMITE = -1  # em SQLite, LIMIT negativo devolve todas as linhas


@dataclass(frozen=True)
class Paginacao:
    limite: int = SEM_LIMITE
    deslocamento: int = 0

    @classmethod
    def da_pagina(cls, pagina, limite):
        return cls(limite, (pagina - 1) * limite)


TUDO = Paginacao()
