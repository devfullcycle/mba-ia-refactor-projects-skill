"""Campos públicos de cada entidade. A senha nunca é incluída."""
from src.utils.datas import utc_agora


def _data(valor):
    return str(valor) if valor else None


def task(entidade):
    return {
        "id": entidade.id,
        "title": entidade.title,
        "description": entidade.description,
        "status": entidade.status,
        "priority": entidade.priority,
        "user_id": entidade.user_id,
        "category_id": entidade.category_id,
        "created_at": str(entidade.created_at),
        "updated_at": str(entidade.updated_at),
        "due_date": _data(entidade.due_date),
        "tags": entidade.tags.split(",") if entidade.tags else [],
    }


def task_detalhada(entidade):
    return {**task(entidade), "overdue": entidade.is_overdue(utc_agora())}


def task_listada(entidade):
    return {
        **task_detalhada(entidade),
        "user_name": entidade.user.name if entidade.user else None,
        "category_name": entidade.category.name if entidade.category else None,
    }


def task_do_usuario(entidade):
    return {
        "id": entidade.id,
        "title": entidade.title,
        "description": entidade.description,
        "status": entidade.status,
        "priority": entidade.priority,
        "created_at": str(entidade.created_at),
        "due_date": _data(entidade.due_date),
        "overdue": entidade.is_overdue(utc_agora()),
    }


def user(entidade):
    return {
        "id": entidade.id,
        "name": entidade.name,
        "email": entidade.email,
        "role": entidade.role,
        "active": entidade.active,
        "created_at": str(entidade.created_at),
    }


def category(entidade):
    return {
        "id": entidade.id,
        "name": entidade.name,
        "description": entidade.description,
        "color": entidade.color,
        "created_at": str(entidade.created_at),
    }
