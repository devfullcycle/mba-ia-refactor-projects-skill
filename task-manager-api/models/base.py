from database import db, transaction


class BaseModel(db.Model):
    __abstract__ = True

    @classmethod
    def find_by_id(cls, entity_id):
        return db.session.get(cls, entity_id)

    @classmethod
    def find_all(cls):
        return db.session.execute(db.select(cls).order_by(cls.id)).scalars().all()

    @classmethod
    def count(cls):
        return db.session.execute(db.select(db.func.count(cls.id))).scalar_one()

    def apply_changes(self, changes):
        for field, value in changes.items():
            setattr(self, field, value)

    def save(self):
        with transaction() as session:
            session.add(self)

    def delete(self):
        with transaction() as session:
            session.delete(self)
