import logging
import secrets
import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash
from config.settings import Config

logger = logging.getLogger(__name__)


def get_db():
    """Retorna uma conexão SQLite associada ao contexto da requisição atual."""
    if "db" not in g:
        db_path = current_app.config.get("DB_PATH", Config.DB_PATH)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Fecha a conexão do banco de dados ao final da requisição."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def check_connection():
    """Verifica a conectividade ativa com o banco de dados via consulta atômica (SELECT 1)."""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT 1")
        return cursor.fetchone() is not None
    except Exception as exc:
        logger.warning("Falha na verificação de conectividade com o banco: %s", exc)
        return False


def reset_all_tables():
    """Limpa todas as tabelas da loja dentro de uma transação atômica."""
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("DELETE FROM itens_pedido")
        cursor.execute("DELETE FROM pedidos")
        cursor.execute("DELETE FROM produtos")
        cursor.execute("DELETE FROM usuarios")
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db(app=None):
    """Inicializa as tabelas do schema e popula dados iniciais com integridade referencial."""
    db_path = app.config.get("DB_PATH", Config.DB_PATH) if app is not None else Config.DB_PATH
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            descricao TEXT,
            preco REAL NOT NULL,
            estoque INTEGER NOT NULL,
            categoria TEXT NOT NULL,
            ativo INTEGER DEFAULT 1,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            tipo TEXT DEFAULT 'cliente',
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pendente',
            total REAL NOT NULL,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS itens_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            produto_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos (id) ON DELETE CASCADE,
            FOREIGN KEY (produto_id) REFERENCES produtos (id)
        )
    """)
    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM produtos")
    if cursor.fetchone()[0] == 0:
        produtos = [
            ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
            ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
            ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
            ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
            ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
            ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
            ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
            ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
            ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
            ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
        ]
        cursor.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            produtos
        )

        admin_pwd = (
            app.config.get("SEED_ADMIN_PASSWORD") if app is not None else Config.SEED_ADMIN_PASSWORD
        ) or secrets.token_urlsafe(12)
        default_pwd = (
            app.config.get("SEED_DEFAULT_PASSWORD") if app is not None else Config.SEED_DEFAULT_PASSWORD
        ) or secrets.token_urlsafe(12)

        usuarios = [
            ("Admin", "admin@loja.com", generate_password_hash(admin_pwd), "admin"),
            ("João Silva", "joao@email.com", generate_password_hash(default_pwd), Config.DEFAULT_USER_ROLE),
            ("Maria Santos", "maria@email.com", generate_password_hash(default_pwd), Config.DEFAULT_USER_ROLE),
        ]
        cursor.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            usuarios
        )
        conn.commit()
        logger.info("Banco inicializado com dados seed (credenciais definidas via ambiente ou geradas aleatoriamente).")

    conn.close()

    if app is not None:
        app.teardown_appcontext(close_db)
