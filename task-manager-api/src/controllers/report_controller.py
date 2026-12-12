class ReportController:
    def __init__(self, service):
        self._service = service

    def estatisticas(self):
        return self._service.estatisticas()

    def resumo(self):
        return self._service.resumo()

    def por_usuario(self, user_id):
        return self._service.por_usuario(user_id)
