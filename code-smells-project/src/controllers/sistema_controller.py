from src.controllers.schemas import SQL_OBRIGATORIO, QuerySchema, validar


class SistemaController:
    def __init__(self, service):
        self._service = service

    def contagens(self):
        return self._service.contagens()

    def resetar_banco(self):
        self._service.resetar_banco()

    def executar_query(self, corpo):
        return self._service.executar_query(validar(QuerySchema(), corpo, SQL_OBRIGATORIO)["sql"])
