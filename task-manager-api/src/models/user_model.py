from src.config.database import db
from src.utils.datas import utc_agora

ROLE_USER = "user"
ROLE_ADMIN = "admin"
ROLE_MANAGER = "manager"
ROLES_VALIDOS = (ROLE_USER, ROLE_ADMIN, ROLE_MANAGER)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # hash bcrypt
    role = db.Column(db.String(50), default=ROLE_USER)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_agora)

    def is_admin(self):
        return self.role == ROLE_ADMIN
