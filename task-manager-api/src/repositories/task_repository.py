from sqlalchemy.orm import joinedload

from src.config.database import db
from src.models.task_model import STATUS_DONE, Task
from src.repositories.base_repository import BaseRepository


class TaskRepository(BaseRepository):
    model = Task

    def listar_com_relacoes(self, paginacao=None):
        consulta = db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
        return self._listar(consulta, paginacao)

    def listar_por_usuario(self, user_id, paginacao=None):
        return self._listar(db.select(Task).filter_by(user_id=user_id), paginacao)

    def pesquisar(self, termo=None, status=None, priority=None, user_id=None, paginacao=None):
        consulta = db.select(Task)
        if termo:
            consulta = consulta.where(
                db.or_(Task.title.like(f"%{termo}%"), Task.description.like(f"%{termo}%"))
            )
        filtros = {"status": status, "priority": priority, "user_id": user_id}
        consulta = consulta.filter_by(
            **{campo: valor for campo, valor in filtros.items() if valor is not None}
        )
        return self._listar(consulta, paginacao)

    def listar_atrasadas(self, agora):
        return self._listar(db.select(Task).where(Task.is_overdue(agora)))

    def contar_atrasadas(self, agora):
        return self._contar(Task.is_overdue(agora))

    def contar_criadas_desde(self, data):
        return self._contar(Task.created_at >= data)

    def contar_concluidas_desde(self, data):
        return self._contar(Task.status == STATUS_DONE, Task.updated_at >= data)

    def contar_por_status(self):
        return self._agrupar(Task.status)

    def contar_por_prioridade(self):
        return self._agrupar(Task.priority)

    def contar_por_usuario(self):
        return self._agrupar(Task.user_id)

    def contar_concluidas_por_usuario(self):
        return self._agrupar(Task.user_id, Task.status == STATUS_DONE)

    def contar_por_categoria(self):
        return self._agrupar(Task.category_id)

    def _contar(self, *condicoes):
        return self._session.execute(
            db.select(db.func.count(Task.id)).where(*condicoes)
        ).scalar_one()

    def _agrupar(self, coluna, *condicoes):
        consulta = db.select(coluna, db.func.count(Task.id)).where(*condicoes).group_by(coluna)
        return dict(self._session.execute(consulta).all())
