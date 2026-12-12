from src.config.database import db
from src.models.user_model import User
from src.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository):
    model = User

    def listar(self, paginacao=None):
        return self._listar(db.select(User), paginacao)

    def buscar_por_email(self, email):
        return self._session.execute(
            db.select(User).filter_by(email=email)
        ).scalar_one_or_none()
