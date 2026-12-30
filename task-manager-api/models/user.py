import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models.base import BaseModel
from utils.helpers import utc_now

ROLE_USER = 'user'
ROLE_ADMIN = 'admin'
ROLE_MANAGER = 'manager'
VALID_ROLES = (ROLE_USER, ROLE_ADMIN, ROLE_MANAGER)
STAFF_ROLES = (ROLE_ADMIN, ROLE_MANAGER)
MIN_PASSWORD_LENGTH = 4

# Explícito porque o padrão do Werkzeug (scrypt) não existe em todos os builds do Python.
PASSWORD_HASH_METHOD = 'pbkdf2:sha256'
LEGACY_MD5_PATTERN = re.compile(r'[0-9a-f]{32}')


class User(BaseModel):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=ROLE_USER)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(db.select(cls).filter_by(email=email)).scalar_one_or_none()

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password, method=PASSWORD_HASH_METHOD)

    def has_legacy_password(self):
        """Senhas gravadas em MD5 antes da troca de algoritmo."""
        return LEGACY_MD5_PATTERN.fullmatch(self.password) is not None

    def check_password(self, raw_password):
        if self.has_legacy_password():
            legacy_hash = hashlib.md5(raw_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, raw_password)

    def is_admin(self):
        return self.role == ROLE_ADMIN
