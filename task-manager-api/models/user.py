import hashlib
import hmac
import logging
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models.base import WRITE_ERRORS, BaseModel
from models.task import Task
from utils.helpers import utc_now

logger = logging.getLogger(__name__)

LEGACY_MD5_PATTERN = re.compile(r'[0-9a-f]{32}')


class User(BaseModel):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def list_with_task_count(cls):
        """Pares (usuário, quantidade de tasks), inclusive usuários sem tasks."""
        query = (
            db.select(cls, db.func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(query).all()

    @classmethod
    def list_productivity(cls):
        """Linhas (id, nome, total de tasks, tasks concluídas) de cada usuário."""
        completed = db.func.count(db.case((Task.status == 'done', Task.id)))
        query = (
            db.select(cls.id, cls.name, db.func.count(Task.id), completed)
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(query).all()

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        if self._has_legacy_password():
            # Bancos criados antes da troca de algoritmo guardam MD5 sem salt.
            digest = hashlib.md5(password.encode()).hexdigest()
            return hmac.compare_digest(digest, self.password)
        return check_password_hash(self.password, password)

    def upgrade_legacy_password(self, password):
        """Troca o MD5 pelo hash atual. Chame só depois de check_password confirmar a senha."""
        if not self._has_legacy_password():
            return
        user_id = self.id
        # A condição sobre o hash antigo evita desfazer uma troca de senha simultânea.
        statement = (
            db.update(User)
            .where(User.id == user_id, User.password == self.password)
            .values(password=generate_password_hash(password))
        )
        try:
            db.session.execute(statement)
            db.session.commit()
        except WRITE_ERRORS:
            # O login continua válido; a troca será tentada no próximo.
            db.session.rollback()
            logger.exception('falha ao atualizar hash legado usuario=%s', user_id)

    def _has_legacy_password(self):
        return LEGACY_MD5_PATTERN.fullmatch(self.password) is not None

    def _delete_dependents(self):
        db.session.execute(db.delete(Task).where(Task.user_id == self.id))
