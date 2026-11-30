import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash
from config.settings import Config
from middlewares.error_handler import ConflictError, ValidationError
from .database import get_db


class UsuarioModel:
    @staticmethod
    def _format_row(row):
        if not row:
            return None
        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"],
            "criado_em": row["criado_em"]
        }

    @classmethod
    def listar_todos(cls):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios")
        rows = cursor.fetchall()
        return [cls._format_row(row) for row in rows]

    @classmethod
    def buscar_por_id(cls, user_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return cls._format_row(row)

    @classmethod
    def criar(cls, nome, email, senha, tipo=Config.DEFAULT_USER_ROLE):
        if not senha:
            raise ValidationError("Senha é obrigatória")

        db = get_db()
        cursor = db.cursor()
        senha_hash = generate_password_hash(senha)
        try:
            cursor.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo)
            )
            db.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            db.rollback()
            raise ConflictError("Email já cadastrado")

    @classmethod
    def autenticar(cls, email, senha):
        if not email or not senha:
            return None

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = ?", (email,))
        row = cursor.fetchone()
        if not row:
            return None

        if not check_password_hash(row["senha"], senha):
            return None

        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"]
        }

    @classmethod
    def contar(cls):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        return cursor.fetchone()[0]
