from src.controllers.schemas import UserSchema, validar_corpo, validar_paginacao


class UserController:
    def __init__(self, service):
        self._service = service

    def listar(self, argumentos):
        return self._service.listar_com_contagem(validar_paginacao(argumentos))

    def obter(self, user_id):
        return self._service.obter(user_id)

    def listar_tasks(self, user_id, argumentos):
        return self._service.listar_tasks(user_id, validar_paginacao(argumentos))

    def criar(self, dados):
        return self._service.criar(validar_corpo(UserSchema(), dados))

    def atualizar(self, user_id, dados, solicitante):
        dados = validar_corpo(UserSchema(), dados, parcial=True)
        return self._service.atualizar(user_id, dados, solicitante)

    def excluir(self, user_id):
        self._service.excluir(user_id)
