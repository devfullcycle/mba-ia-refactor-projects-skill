from dataclasses import dataclass, field

TIPO_CLIENTE = "cliente"


@dataclass(frozen=True)
class Usuario:
    id: int
    nome: str
    email: str
    senha_hash: str = field(repr=False)
    tipo: str
    criado_em: str
