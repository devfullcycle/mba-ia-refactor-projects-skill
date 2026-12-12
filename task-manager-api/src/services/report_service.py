from collections import Counter
from datetime import timedelta

from src.models.task_model import PRIORIDADES, STATUS_DONE, STATUS_VALIDOS
from src.utils.datas import utc_agora
from src.utils.errors import NotFoundError
from src.utils.numeros import calcular_percentual

DIAS_ATIVIDADE_RECENTE = 7


class ReportService:
    def __init__(self, tasks, users, categories):
        self._tasks = tasks
        self._users = users
        self._categories = categories

    def estatisticas(self):
        por_status = self._tasks.contar_por_status()
        total = sum(por_status.values())
        return {
            "total": total,
            **_contagem_por_status(por_status),
            "overdue": self._tasks.contar_atrasadas(utc_agora()),
            "completion_rate": calcular_percentual(por_status.get(STATUS_DONE, 0), total),
        }

    def resumo(self):
        agora = utc_agora()
        inicio_recente = agora - timedelta(days=DIAS_ATIVIDADE_RECENTE)
        por_status = self._tasks.contar_por_status()
        por_prioridade = self._tasks.contar_por_prioridade()
        produtividade = self._produtividade()
        atrasadas = [
            {
                "id": task.id,
                "title": task.title,
                "due_date": str(task.due_date),
                "days_overdue": (agora - task.due_date).days,
            }
            for task in self._tasks.listar_atrasadas(agora)
        ]
        return {
            "generated_at": str(agora),
            "overview": {
                "total_tasks": sum(por_status.values()),
                "total_users": len(produtividade),
                "total_categories": self._categories.contar(),
            },
            "tasks_by_status": _contagem_por_status(por_status),
            "tasks_by_priority": {
                nome: por_prioridade.get(nivel, 0) for nivel, nome in PRIORIDADES.items()
            },
            "overdue": {"count": len(atrasadas), "tasks": atrasadas},
            "recent_activity": {
                "tasks_created_last_7_days": self._tasks.contar_criadas_desde(inicio_recente),
                "tasks_completed_last_7_days": self._tasks.contar_concluidas_desde(
                    inicio_recente
                ),
            },
            "user_productivity": produtividade,
        }

    def por_usuario(self, user_id):
        user = self._users.buscar(user_id)
        if user is None:
            raise NotFoundError("Usuário não encontrado")
        agora = utc_agora()
        tasks = self._tasks.listar_por_usuario(user_id)
        por_status = Counter(task.status for task in tasks)
        return {
            "user": {"id": user.id, "name": user.name, "email": user.email},
            "statistics": {
                "total_tasks": len(tasks),
                **_contagem_por_status(por_status),
                "overdue": sum(task.is_overdue(agora) for task in tasks),
                "high_priority": sum(task.is_high_priority() for task in tasks),
                "completion_rate": calcular_percentual(por_status[STATUS_DONE], len(tasks)),
            },
        }

    def _produtividade(self):
        totais = self._tasks.contar_por_usuario()
        concluidas = self._tasks.contar_concluidas_por_usuario()
        return [
            {
                "user_id": user.id,
                "user_name": user.name,
                "total_tasks": totais.get(user.id, 0),
                "completed_tasks": concluidas.get(user.id, 0),
                "completion_rate": calcular_percentual(
                    concluidas.get(user.id, 0), totais.get(user.id, 0)
                ),
            }
            for user in self._users.listar()
        ]


def _contagem_por_status(por_status):
    return {status: por_status.get(status, 0) for status in STATUS_VALIDOS}
