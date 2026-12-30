from sqlalchemy.orm import joinedload

from database import db
from models.base import BaseModel
from utils.helpers import utc_now

STATUS_PENDING = 'pending'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_DONE = 'done'
STATUS_CANCELLED = 'cancelled'
VALID_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
CLOSED_STATUSES = (STATUS_DONE, STATUS_CANCELLED)

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_LIMIT = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200


class Task(BaseModel):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # Consultas

    @classmethod
    def _find(cls, *filters, options=()):
        query = db.select(cls).where(*filters).options(*options).order_by(cls.id)
        return db.session.execute(query).scalars().all()

    @classmethod
    def _count(cls, *filters):
        query = db.select(db.func.count(cls.id)).where(*filters)
        return db.session.execute(query).scalar_one()

    @classmethod
    def _count_grouped(cls, column):
        query = db.select(column, db.func.count(cls.id)).group_by(column)
        return {key: total for key, total in db.session.execute(query)}

    @classmethod
    def find_all_with_relations(cls):
        return cls._find(options=(joinedload(cls.user), joinedload(cls.category)))

    @classmethod
    def find_by_user(cls, user_id):
        return cls._find(cls.user_id == user_id)

    @classmethod
    def find_overdue(cls, now):
        """Mesma regra de is_overdue, aplicada pelo banco."""
        return cls._find(cls.due_date < now, cls.status.not_in(CLOSED_STATUSES))

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        filters = []
        if text:
            filters.append(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            filters.append(cls.status == status)
        if priority is not None:
            filters.append(cls.priority == priority)
        if user_id is not None:
            filters.append(cls.user_id == user_id)
        return cls._find(*filters)

    @classmethod
    def count_by_status(cls):
        return cls._count_grouped(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_grouped(cls.priority)

    @classmethod
    def count_by_category(cls):
        return cls._count_grouped(cls.category_id)

    @classmethod
    def count_by_user(cls):
        return cls._count_grouped(cls.user_id)

    @classmethod
    def count_done_by_user(cls):
        query = (
            db.select(cls.user_id, db.func.count(cls.id))
            .where(cls.status == STATUS_DONE)
            .group_by(cls.user_id)
        )
        return {user_id: total for user_id, total in db.session.execute(query)}

    @classmethod
    def count_created_since(cls, start):
        return cls._count(cls.created_at >= start)

    @classmethod
    def count_done_since(cls, start):
        return cls._count(cls.status == STATUS_DONE, cls.updated_at >= start)

    # Regras

    def is_overdue(self, now=None):
        if self.due_date is None or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utc_now())

    def is_high_priority(self):
        return self.priority <= HIGH_PRIORITY_LIMIT

    # Serialização

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    def to_detail_dict(self):
        return {**self.to_dict(), 'overdue': self.is_overdue()}

    def to_list_dict(self):
        return {
            **self.to_detail_dict(),
            'user_name': self.user.name if self.user else None,
            'category_name': self.category.name if self.category else None,
        }

    def to_user_task_dict(self):
        omitted = ('user_id', 'category_id', 'updated_at', 'tags')
        return {key: value for key, value in self.to_detail_dict().items() if key not in omitted}
