PRODUTOS = (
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

# Usuários de exemplo para desenvolvimento. As senhas ficam apenas como hash.
USUARIOS = (
    (
        "Admin",
        "admin@loja.com",
        "pbkdf2:sha256:1000000$6HtZLczJiKagqz70$64da5cb167a3a6df9a84d2eaabc55c43673217c5c5a8df80bfd2a0fb645a2dd4",
        "admin",
    ),
    (
        "João Silva",
        "joao@email.com",
        "pbkdf2:sha256:1000000$CZxYvxCkmaLM5ywH$e28ee137a7493a3b2d92ef796f5068b8339c9289474f738f4fdaaca2b9313e15",
        "cliente",
    ),
    (
        "Maria Santos",
        "maria@email.com",
        "pbkdf2:sha256:1000000$76K1JGIP5NA1mGni$4790a07e5f61afa9a0ffad4266f14f4689166c14124a6849998c1a38ed89a2aa",
        "cliente",
    ),
)


def _esta_vazia(db, tabela):
    return db.execute(f"SELECT 1 FROM {tabela} LIMIT 1").fetchone() is None


def popular_banco(db):
    """Insere os dados de exemplo somente quando não há produtos cadastrados."""
    if not _esta_vazia(db, "produtos"):
        return
    with db:
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS,
        )
        if _esta_vazia(db, "usuarios"):
            db.executemany(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)", USUARIOS
            )
