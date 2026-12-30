import logging

from sqlalchemy.exc import IntegrityError

from database import transaction
from models.user import ROLE_USER
from utils.errors import ConflictError, ForbiddenError

logger = logging.getLogger(__name__)

EMAIL_IN_USE = 'Email já cadastrado'
ADMIN_ONLY_FIELDS = ('role', 'active')


class UserService:
    def __init__(self, user_model, task_model):
        self.user_model = user_model
        self.task_model = task_model

    def list_with_task_count(self):
        task_counts = self.task_model.count_by_user()
        return [(user, task_counts.get(user.id, 0)) for user in self.user_model.find_all()]

    def create(self, data, actor=None):
        if data['role'] != ROLE_USER and not self._is_admin(actor):
            raise ForbiddenError('Apenas administradores podem definir o role')
        user = self.user_model()
        self._save(user, data)
        logger.info('Usuário criado: user_id=%s', user.id)
        return user

    def update(self, user, changes, actor):
        if any(field in changes for field in ADMIN_ONLY_FIELDS) and not self._is_admin(actor):
            raise ForbiddenError('Apenas administradores podem alterar role ou active')
        self._save(user, changes)
        logger.info('Usuário atualizado: user_id=%s', user.id)
        return user

    def delete(self, user):
        user_id = user.id
        with transaction() as session:
            for task in self.task_model.find_by_user(user_id):
                session.delete(task)
            session.delete(user)
        logger.info('Usuário deletado: user_id=%s', user_id)

    def _save(self, user, data):
        fields = dict(data)
        if 'email' in fields:
            existing = self.user_model.find_by_email(fields['email'])
            if existing and existing is not user:
                raise ConflictError(EMAIL_IN_USE)
        password = fields.pop('password', None)
        user.apply_changes(fields)
        if password is not None:
            user.set_password(password)
        try:
            user.save()
        except IntegrityError as error:
            # Outra requisição gravou o mesmo email depois da verificação acima.
            raise ConflictError(EMAIL_IN_USE) from error

    @staticmethod
    def _is_admin(actor):
        return actor is not None and actor.is_admin()
