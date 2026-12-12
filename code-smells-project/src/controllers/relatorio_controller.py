class RelatorioController:
    def __init__(self, service):
        self._service = service

    def vendas(self):
        return self._service.vendas()
