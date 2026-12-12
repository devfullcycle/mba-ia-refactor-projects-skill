from src.config.database import db
from src.utils.datas import utc_agora

COR_PADRAO = "#000000"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=COR_PADRAO)
    created_at = db.Column(db.DateTime, default=utc_agora)
