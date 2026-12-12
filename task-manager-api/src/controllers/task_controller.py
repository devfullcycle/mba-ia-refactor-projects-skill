from src.controllers.schemas import (
    TaskSchema,
    validar_corpo,
    validar_paginacao,
    validar_pesquisa,
)


class TaskController:
    def __init__(self, service):
        self._service = service

    def listar(self, argumentos):
        return self._service.listar(validar_paginacao(argumentos))

    def pesquisar(self, argumentos):
        return self._service.pesquisar(
            validar_pesquisa(argumentos), validar_paginacao(argumentos)
        )

    def obter(self, task_id):
        return self._service.obter(task_id)

    def criar(self, dados):
        return self._service.criar(validar_corpo(TaskSchema(), dados))

    def atualizar(self, task_id, dados):
        return self._service.atualizar(task_id, validar_corpo(TaskSchema(), dados, parcial=True))

    def excluir(self, task_id):
        self._service.excluir(task_id)
