from datetime import datetime, timezone, timedelta
from sqlalchemy import case, func
from sqlalchemy.orm import joinedload
from database import db
from models.task import Task
from models.user import User
from models.category import Category
from utils.helpers import calculate_percentage


class ReportController:

    @staticmethod
    def get_summary_report():
        """Gera relatório consolidado utilizando consultas agrupadas (GROUP BY) e JOINs sem N+1."""
        now = datetime.now(timezone.utc)
        now_naive = now.replace(tzinfo=None)

        status_counts = dict(
            db.session.query(Task.status, func.count(Task.id))
            .group_by(Task.status)
            .all()
        )
        priority_counts = dict(
            db.session.query(Task.priority, func.count(Task.id))
            .group_by(Task.priority)
            .all()
        )

        total_tasks = sum(status_counts.values())
        total_users = db.session.query(func.count(User.id)).scalar() or 0
        total_categories = db.session.query(func.count(Category.id)).scalar() or 0

        open_with_due = Task.query.filter(
            Task.due_date.isnot(None),
            Task.status.notin_(('done', 'cancelled')),
        ).all()
        overdue_list = [
            {
                'id': t.id,
                'title': t.title,
                'due_date': str(t.due_date),
                'days_overdue': t.days_overdue(),
            }
            for t in open_with_due
            if t.is_overdue()
        ]

        seven_days_ago = now_naive - timedelta(days=7)
        recent_tasks = db.session.query(func.count(Task.id)).filter(Task.created_at >= seven_days_ago).scalar() or 0
        recent_done = (
            db.session.query(func.count(Task.id))
            .filter(Task.status == 'done', Task.updated_at >= seven_days_ago)
            .scalar()
            or 0
        )

        # Consulta agregada única com OUTER JOIN + GROUP BY (zero N+1 por usuário)
        user_rows = (
            db.session.query(
                User.id,
                User.name,
                func.count(Task.id).label('total_tasks'),
                func.coalesce(
                    func.sum(case((Task.status == 'done', 1), else_=0)),
                    0,
                ).label('completed_tasks'),
            )
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id, User.name)
            .all()
        )
        user_stats = [
            {
                'user_id': row.id,
                'user_name': row.name,
                'total_tasks': row.total_tasks,
                'completed_tasks': int(row.completed_tasks or 0),
                'completion_rate': calculate_percentage(int(row.completed_tasks or 0), row.total_tasks),
            }
            for row in user_rows
        ]

        report = {
            'generated_at': str(now),
            'overview': {
                'total_tasks': total_tasks,
                'total_users': total_users,
                'total_categories': total_categories,
            },
            'tasks_by_status': {
                'pending': status_counts.get('pending', 0),
                'in_progress': status_counts.get('in_progress', 0),
                'done': status_counts.get('done', 0),
                'cancelled': status_counts.get('cancelled', 0),
            },
            'tasks_by_priority': {
                'critical': priority_counts.get(1, 0),
                'high': priority_counts.get(2, 0),
                'medium': priority_counts.get(3, 0),
                'low': priority_counts.get(4, 0),
                'minimal': priority_counts.get(5, 0),
            },
            'overdue': {
                'count': len(overdue_list),
                'tasks': overdue_list,
            },
            'recent_activity': {
                'tasks_created_last_7_days': recent_tasks,
                'tasks_completed_last_7_days': recent_done,
            },
            'user_productivity': user_stats,
        }

        return report, 200

    @staticmethod
    def get_user_report(user_id: int):
        user = User.query.options(joinedload(User.tasks)).filter(User.id == user_id).first()
        if not user:
            return {'error': 'Usuário não encontrado'}, 404

        tasks = user.tasks
        total = len(tasks)
        done = sum(1 for t in tasks if t.status == 'done')
        pending = sum(1 for t in tasks if t.status == 'pending')
        in_progress = sum(1 for t in tasks if t.status == 'in_progress')
        cancelled = sum(1 for t in tasks if t.status == 'cancelled')
        overdue = sum(1 for t in tasks if t.is_overdue())
        high_priority = sum(1 for t in tasks if t.priority <= 2)

        report = {
            'user': {
                'id': user.id,
                'name': user.name,
                'email': user.email,
            },
            'statistics': {
                'total_tasks': total,
                'done': done,
                'pending': pending,
                'in_progress': in_progress,
                'cancelled': cancelled,
                'overdue': overdue,
                'high_priority': high_priority,
                'completion_rate': calculate_percentage(done, total)
            }
        }
        return report, 200
