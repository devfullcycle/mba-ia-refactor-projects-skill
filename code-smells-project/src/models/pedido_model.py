from dataclasses import dataclass, field

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = [STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO]
QUANTIDADE_MINIMA = 1


@dataclass(frozen=True)
class ItemPedido:
    produto_id: int
    produto_nome: str
    quantidade: int
    preco_unitario: float


@dataclass(frozen=True)
class Pedido:
    id: int
    usuario_id: int
    status: str
    total: float
    criado_em: str
    itens: list[ItemPedido] = field(default_factory=list)


@dataclass(frozen=True)
class ResumoVendas:
    total_pedidos: int
    faturamento: float
    pendentes: int
    aprovados: int
    cancelados: int
