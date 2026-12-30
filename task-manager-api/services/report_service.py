from collections import Counter
from datetime import timedelta

from models.task import PRIORITY_LABELS, STATUS_DONE, VALID_STATUSES
from utils.helpers import calculate_percentage, utc_now

RECENT_ACTIVITY_DAYS = 7


class ReportService:
    def __init__(self, task_model, user_model, category_model):
        self.task_model = task_model
        self.user_model = user_model
        self.category_model = category_model

    def task_stats(self):
        status_counts = self.task_model.count_by_status()
        total = sum(status_counts.values())
        return {
            'total': total,
            **self._fill_statuses(status_counts),
            'overdue': len(self.task_model.find_overdue(utc_now())),
            'completion_rate': calculate_percentage(status_counts.get(STATUS_DONE, 0), total),
        }

    def summary(self):
        now = utc_now()
        recent_start = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        status_counts = self.task_model.count_by_status()
        priority_counts = self.task_model.count_by_priority()
        overdue_tasks = self.task_model.find_overdue(now)
        users = self.user_model.find_all()

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': sum(status_counts.values()),
                'total_users': len(users),
                'total_categories': self.category_model.count(),
            },
            'tasks_by_status': self._fill_statuses(status_counts),
            'tasks_by_priority': {
                label: priority_counts.get(priority, 0)
                for priority, label in PRIORITY_LABELS.items()
            },
            'overdue': {
                'count': len(overdue_tasks),
                'tasks': [
                    {
                        'id': task.id,
                        'title': task.title,
                        'due_date': str(task.due_date),
                        'days_overdue': (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            'recent_activity': {
                'tasks_created_last_7_days': self.task_model.count_created_since(recent_start),
                'tasks_completed_last_7_days': self.task_model.count_done_since(recent_start),
            },
            'user_productivity': self._user_productivity(users),
        }

    def user_report(self, user):
        now = utc_now()
        tasks = self.task_model.find_by_user(user.id)
        status_counts = Counter(task.status for task in tasks)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                **self._fill_statuses(status_counts),
                'overdue': sum(task.is_overdue(now) for task in tasks),
                'high_priority': sum(task.is_high_priority() for task in tasks),
                'completion_rate': calculate_percentage(status_counts[STATUS_DONE], len(tasks)),
            },
        }

    def _user_productivity(self, users):
        total_counts = self.task_model.count_by_user()
        done_counts = self.task_model.count_done_by_user()
        productivity = []
        for user in users:
            total = total_counts.get(user.id, 0)
            completed = done_counts.get(user.id, 0)
            productivity.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            })
        return productivity

    @staticmethod
    def _fill_statuses(status_counts):
        return {status: status_counts.get(status, 0) for status in VALID_STATUSES}
