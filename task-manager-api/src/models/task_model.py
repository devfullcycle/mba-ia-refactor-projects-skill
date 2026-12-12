from sqlalchemy.ext.hybrid import hybrid_method

from src.config.database import db
from src.utils.datas import utc_agora

STATUS_PENDING = "pending"
STATUS_IN_PROGRESS = "in_progress"
STATUS_DONE = "done"
STATUS_CANCELLED = "cancelled"
STATUS_VALIDOS = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
STATUS_FINAIS = (STATUS_DONE, STATUS_CANCELLED)

TITULO_MIN = 3
TITULO_MAX = 200

PRIORIDADES = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}
PRIORIDADE_MIN = min(PRIORIDADES)
PRIORIDADE_MAX = max(PRIORIDADES)
PRIORIDADE_PADRAO = 3
PRIORIDADE_ALTA_MAX = 2  # 1 e 2 contam como prioridade alta


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(TITULO_MAX), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=PRIORIDADE_PADRAO)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, default=utc_agora)
    updated_at = db.Column(db.DateTime, default=utc_agora, onupdate=utc_agora)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship(
        "User", backref=db.backref("tasks", cascade="all, delete", passive_deletes=True)
    )
    category = db.relationship("Category", backref=db.backref("tasks", passive_deletes=True))

    @hybrid_method
    def is_overdue(self, agora):
        return bool(
            self.due_date and self.due_date < agora and self.status not in STATUS_FINAIS
        )

    @is_overdue.expression
    def is_overdue(cls, agora):
        """Mesma regra em SQL, para filtrar no banco."""
        return db.and_(cls.due_date < agora, cls.status.not_in(STATUS_FINAIS))

    def is_high_priority(self):
        return self.priority <= PRIORIDADE_ALTA_MAX
