from src.config.database import db
from src.models.category_model import Category
from src.repositories.base_repository import BaseRepository


class CategoryRepository(BaseRepository):
    model = Category

    def listar(self, paginacao=None):
        return self._listar(db.select(Category), paginacao)

    def contar(self):
        return self._session.execute(db.select(db.func.count(Category.id))).scalar_one()
