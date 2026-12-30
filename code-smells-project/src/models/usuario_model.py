TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"


class UsuarioModel:
    def __init__(self, obter_conexao):
        self._conexao = obter_conexao

    def listar(self):
        return self._conexao().execute(
            f"SELECT {COLUNAS_PUBLICAS} FROM usuarios ORDER BY id"
        ).fetchall()

    def buscar_por_id(self, usuario_id):
        return self._conexao().execute(
            f"SELECT {COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()

    def listar_credenciais(self, email):
        """Pode retornar mais de um registro: bancos antigos aceitavam emails repetidos."""
        return self._conexao().execute(
            "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchall()

    def criar(self, nome, email, senha_hash):
        """Retorna o id criado, ou None se o email já estiver cadastrado."""
        with self._conexao() as db:
            resultado = db.execute(
                """
                INSERT INTO usuarios (nome, email, senha, tipo)
                SELECT ?, ?, ?, ?
                WHERE NOT EXISTS (SELECT 1 FROM usuarios WHERE email = ?)
                """,
                (nome, email, senha_hash, TIPO_CLIENTE, email),
            )
        return resultado.lastrowid if resultado.rowcount > 0 else None

    def atualizar_senha(self, usuario_id, senha_hash):
        with self._conexao() as db:
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, usuario_id))
