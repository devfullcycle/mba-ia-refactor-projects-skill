import logging
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from database import db
from models.category import Category
from models.task import Task
from utils.helpers import DEFAULT_COLOR, is_valid_color, sanitize_string

logger = logging.getLogger(__name__)


class CategoryController:

    @staticmethod
    def get_all_categories():
        """Recupera categorias e quantidade de tarefas com query agregada única (sem N+1)."""
        results = (
            db.session.query(Category, func.count(Task.id).label('task_count'))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .all()
        )
        output = []
        for cat, task_count in results:
            cat_data = cat.to_dict()
            cat_data['task_count'] = task_count
            output.append(cat_data)
        return output, 200

    @staticmethod
    def create_category(data: dict):
        if not isinstance(data, dict) or not data:
            return {'error': 'Dados inválidos'}, 400

        name = sanitize_string(data.get('name'))
        if not name:
            return {'error': 'Nome é obrigatório'}, 400

        color = data.get('color', DEFAULT_COLOR)
        if color and not is_valid_color(color):
            return {'error': 'Cor inválida. Use formato hexadecimal #RRGGBB'}, 400

        category = Category()
        category.name = name
        category.description = data.get('description', '')
        category.color = color or DEFAULT_COLOR

        try:
            db.session.add(category)
            db.session.commit()
            logger.info("Categoria criada: ID %s - '%s'", category.id, category.name)
            return category.to_dict(), 201
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao criar categoria: %s", exc, exc_info=True)
            return {'error': 'Erro ao criar categoria'}, 500

    @staticmethod
    def update_category(cat_id: int, data: dict):
        cat = db.session.get(Category, cat_id)
        if not cat:
            return {'error': 'Categoria não encontrada'}, 404

        if not isinstance(data, dict) or not data:
            return {'error': 'Dados inválidos'}, 400

        if 'name' in data:
            name = sanitize_string(data['name'])
            if name:
                cat.name = name
        if 'description' in data:
            cat.description = data['description']
        if 'color' in data:
            color = data['color']
            if color and not is_valid_color(color):
                return {'error': 'Cor inválida. Use formato hexadecimal #RRGGBB'}, 400
            cat.color = color or DEFAULT_COLOR

        try:
            db.session.commit()
            logger.info("Categoria atualizada: ID %s", cat_id)
            return cat.to_dict(), 200
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao atualizar categoria %s: %s", cat_id, exc, exc_info=True)
            return {'error': 'Erro ao atualizar'}, 500

    @staticmethod
    def delete_category(cat_id: int):
        cat = db.session.get(Category, cat_id)
        if not cat:
            return {'error': 'Categoria não encontrada'}, 404

        try:
            # Validação e desvinculação prévia dos registros dependentes (tasks)
            dependent_tasks = Task.query.filter_by(category_id=cat_id).all()
            if dependent_tasks:
                logger.info("Desvinculando %s tarefa(s) da categoria ID %s", len(dependent_tasks), cat_id)
                for task in dependent_tasks:
                    task.category_id = None

            db.session.delete(cat)
            db.session.commit()
            logger.info("Categoria deletada: ID %s", cat_id)
            return {'message': 'Categoria deletada'}, 200
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao deletar categoria %s: %s", cat_id, exc, exc_info=True)
            return {'error': 'Erro ao deletar'}, 500
