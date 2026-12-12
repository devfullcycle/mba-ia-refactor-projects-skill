import logging

from src.models.task_model import Task
from src.utils.datas import utc_agora
from src.utils.errors import NotFoundError

logger = logging.getLogger(__name__)


class TaskService:
    def __init__(self, tasks, users, categories, notificacoes, transacao):
        self._tasks = tasks
        self._users = users
        self._categories = categories
        self._notificacoes = notificacoes
        self._transacao = transacao

    def listar(self, paginacao=None):
        return self._tasks.listar_com_relacoes(paginacao)

    def pesquisar(self, filtros, paginacao=None):
        return self._tasks.pesquisar(**filtros, paginacao=paginacao)

    def obter(self, task_id):
        task = self._tasks.buscar(task_id)
        if task is None:
            raise NotFoundError("Task não encontrada")
        return task

    def criar(self, dados):
        with self._transacao():
            responsavel = self._validar_relacoes(dados)
            task = Task(**dados)
            self._tasks.adicionar(task)
        logger.info("Task criada: %s", task.id)
        if responsavel:
            self._notificacoes.notificar_task_atribuida(responsavel, task)
        return task

    def atualizar(self, task_id, dados):
        with self._transacao():
            task = self.obter(task_id)
            responsavel_anterior = task.user_id
            responsavel = self._validar_relacoes(dados)
            for campo, valor in dados.items():
                setattr(task, campo, valor)
            task.updated_at = utc_agora()
        logger.info("Task atualizada: %s", task.id)
        if responsavel and responsavel.id != responsavel_anterior:
            self._notificacoes.notificar_task_atribuida(responsavel, task)
        return task

    def excluir(self, task_id):
        with self._transacao():
            self._tasks.remover(self.obter(task_id))
        logger.info("Task deletada: %s", task_id)

    def _validar_relacoes(self, dados):
        """Confere usuário e categoria informados e devolve o responsável, se houver."""
        responsavel = None
        if dados.get("user_id") is not None:
            responsavel = self._users.buscar(dados["user_id"])
            if responsavel is None:
                raise NotFoundError("Usuário não encontrado")
        category_id = dados.get("category_id")
        if category_id is not None and self._categories.buscar(category_id) is None:
            raise NotFoundError("Categoria não encontrada")
        return responsavel
