from sqlalchemy.exc import SQLAlchemyError

from database import db
from utils.errors import PersistenceError

# Além dos erros do SQLAlchemy, o driver recusa alguns valores com exceções nativas,
# como inteiros grandes demais e texto que não pode ser codificado em UTF-8.
WRITE_ERRORS = (SQLAlchemyError, OverflowError, TypeError, ValueError)


class BaseModel(db.Model):
    __abstract__ = True

    @classmethod
    def find(cls, record_id):
        return db.session.get(cls, record_id)

    def save(self, error_message):
        try:
            db.session.add(self)
            db.session.commit()
        except WRITE_ERRORS as error:
            db.session.rollback()
            raise PersistenceError(error_message) from error

    def delete(self, error_message):
        try:
            self._delete_dependents()
            db.session.delete(self)
            db.session.commit()
        except WRITE_ERRORS as error:
            db.session.rollback()
            raise PersistenceError(error_message) from error

    def _delete_dependents(self):
        """Ponto de extensão: exclusões que fazem parte da mesma transação."""
