from dataclasses import dataclass

from src.models.pedido_model import ResumoVendas

# (faturamento acima de, taxa de desconto), da maior faixa para a menor
FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
CASAS_DECIMAIS = 2


@dataclass(frozen=True)
class RelatorioVendas:
    resumo: ResumoVendas
    faturamento_bruto: float
    desconto: float
    faturamento_liquido: float
    ticket_medio: float


def calcular_desconto(faturamento):
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0


class RelatorioService:
    def __init__(self, pedidos):
        self._pedidos = pedidos

    def vendas(self):
        resumo = self._pedidos.resumo_vendas()
        desconto = calcular_desconto(resumo.faturamento)
        ticket_medio = resumo.faturamento / resumo.total_pedidos if resumo.total_pedidos else 0
        return RelatorioVendas(
            resumo=resumo,
            faturamento_bruto=round(resumo.faturamento, CASAS_DECIMAIS),
            desconto=round(desconto, CASAS_DECIMAIS),
            faturamento_liquido=round(resumo.faturamento - desconto, CASAS_DECIMAIS),
            ticket_medio=round(ticket_medio, CASAS_DECIMAIS),
        )
