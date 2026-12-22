"""Criação das tabelas, dados de exemplo e conversão de senhas antigas."""
import logging
from contextlib import closing

from models.conexao import conectar, transacao
from models.senha import esta_com_hash, gerar_hash

logger = logging.getLogger(__name__)

TABELAS = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

PRODUTOS_EXEMPLO = (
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
)

# Senhas iniciais de demonstração; são gravadas somente como hash.
USUARIOS_EXEMPLO = (
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
)


def preparar_banco(caminho):
    with closing(conectar(caminho)) as conexao:
        # Sobrescreve o conteúdo antigo para não deixar senhas em texto puro no arquivo.
        conexao.execute("PRAGMA secure_delete = ON")
        with transacao(conexao):
            for tabela in TABELAS:
                conexao.execute(tabela)
            _inserir_exemplos(conexao)
            _converter_senhas_antigas(conexao)


def _inserir_exemplos(conexao):
    if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    conexao.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_EXEMPLO,
    )
    conexao.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, gerar_hash(senha), tipo) for nome, email, senha, tipo in USUARIOS_EXEMPLO],
    )


def _converter_senhas_antigas(conexao):
    usuarios = conexao.execute("SELECT id, senha FROM usuarios WHERE senha <> ''").fetchall()
    pendentes = [(gerar_hash(u["senha"]), u["id"]) for u in usuarios if not esta_com_hash(u["senha"])]
    if pendentes:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", pendentes)
        logger.info("senhas antigas convertidas para hash: %s", len(pendentes))
