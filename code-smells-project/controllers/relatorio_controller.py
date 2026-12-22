from services.relatorio_service import montar_relatorio


class RelatorioController:
    def __init__(self, pedidos):
        self._pedidos = pedidos

    def vendas(self):
        return {"dados": montar_relatorio(self._pedidos.resumir_vendas()), "sucesso": True}, 200
