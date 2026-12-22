from database import db
from models.base import BaseModel
from utils.helpers import DEFAULT_PRIORITY, FINISHED_STATUSES, utc_now


class Task(BaseModel):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='pending')
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    @classmethod
    def list_with_relations(cls):
        query = (
            db.select(cls)
            .options(db.joinedload(cls.user), db.joinedload(cls.category))
            .order_by(cls.id)
        )
        return db.session.scalars(query).all()

    @classmethod
    def list_by_user(cls, user_id):
        query = db.select(cls).where(cls.user_id == user_id).order_by(cls.id)
        return db.session.scalars(query).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls).order_by(cls.id)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def count_by_status(cls):
        return cls._count_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_by(cls.priority)

    @classmethod
    def _count_by(cls, column):
        query = db.select(column, db.func.count(cls.id)).group_by(column)
        return {value: total for value, total in db.session.execute(query)}

    @classmethod
    def _overdue_condition(cls, now):
        """Versão SQL de is_overdue: mantenha as duas em acordo."""
        return db.and_(
            cls.due_date < now,
            db.func.coalesce(cls.status, '').not_in(FINISHED_STATUSES),
        )

    @classmethod
    def count_overdue(cls, now):
        return db.session.scalar(db.select(db.func.count(cls.id)).where(cls._overdue_condition(now)))

    @classmethod
    def list_overdue(cls, now):
        query = db.select(cls).where(cls._overdue_condition(now)).order_by(cls.id)
        return db.session.scalars(query).all()

    @classmethod
    def count_created_since(cls, since):
        return db.session.scalar(db.select(db.func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_done_since(cls, since):
        query = db.select(db.func.count(cls.id)).where(cls.status == 'done', cls.updated_at >= since)
        return db.session.scalar(query)

    def is_overdue(self, now):
        return bool(self.due_date) and self.due_date < now and self.status not in FINISHED_STATUSES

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
