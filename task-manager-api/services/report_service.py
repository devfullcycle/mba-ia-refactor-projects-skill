"""Regras dos relatórios, que combinam tasks, usuários e categorias."""
from datetime import timedelta

from models import Category, Task, User
from utils.helpers import (
    HIGH_PRIORITY_LIMIT,
    PRIORITY_LABELS,
    RECENT_ACTIVITY_DAYS,
    VALID_STATUSES,
    calculate_percentage,
)


def build_task_stats(now):
    status_counts = Task.count_by_status()
    total = sum(status_counts.values())
    return {
        'total': total,
        **_fill_statuses(status_counts),
        'overdue': Task.count_overdue(now),
        'completion_rate': calculate_percentage(status_counts.get('done', 0), total),
    }


def build_summary(now):
    status_counts = Task.count_by_status()
    priority_counts = Task.count_by_priority()
    productivity = [_productivity_entry(*row) for row in User.list_productivity()]
    overdue_tasks = [_overdue_entry(task, now) for task in Task.list_overdue(now)]
    recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(status_counts.values()),
            'total_users': len(productivity),
            'total_categories': Category.count(),
        },
        'tasks_by_status': _fill_statuses(status_counts),
        'tasks_by_priority': {
            label: priority_counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
        },
        'overdue': {'count': len(overdue_tasks), 'tasks': overdue_tasks},
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(recent_since),
            'tasks_completed_last_7_days': Task.count_done_since(recent_since),
        },
        'user_productivity': productivity,
    }


def build_user_report(user, tasks, now):
    statuses = [task.status for task in tasks]
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            **{status: statuses.count(status) for status in VALID_STATUSES},
            'overdue': sum(task.is_overdue(now) for task in tasks),
            'high_priority': sum(task.priority <= HIGH_PRIORITY_LIMIT for task in tasks),
            'completion_rate': calculate_percentage(statuses.count('done'), len(tasks)),
        },
    }


def _fill_statuses(status_counts):
    return {status: status_counts.get(status, 0) for status in VALID_STATUSES}


def _overdue_entry(task, now):
    return {
        'id': task.id,
        'title': task.title,
        'due_date': str(task.due_date),
        'days_overdue': (now - task.due_date).days,
    }


def _productivity_entry(user_id, name, total, completed):
    return {
        'user_id': user_id,
        'user_name': name,
        'total_tasks': total,
        'completed_tasks': completed,
        'completion_rate': calculate_percentage(completed, total),
    }
