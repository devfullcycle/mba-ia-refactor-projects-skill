CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


class ProdutoModel:
    """Produtos excluídos ficam com ativo = 0 para preservar o histórico de pedidos."""

    def __init__(self, obter_conexao):
        self._conexao = obter_conexao

    def listar(self):
        return self.buscar()

    def buscar(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        condicoes, parametros = ["ativo = 1"], []
        if termo:
            condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            condicoes.append("categoria = ?")
            parametros.append(categoria)
        if preco_min is not None:
            condicoes.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max is not None:
            condicoes.append("preco <= ?")
            parametros.append(preco_max)
        return self._conexao().execute(
            f"SELECT {COLUNAS} FROM produtos WHERE {' AND '.join(condicoes)} ORDER BY id", parametros
        ).fetchall()

    def buscar_por_id(self, produto_id):
        return self._conexao().execute(
            f"SELECT {COLUNAS} FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()

    def criar(self, produto):
        with self._conexao() as db:
            return db.execute(
                """
                INSERT INTO produtos (nome, descricao, preco, estoque, categoria)
                VALUES (:nome, :descricao, :preco, :estoque, :categoria)
                """,
                produto,
            ).lastrowid

    def atualizar(self, produto_id, produto):
        with self._conexao() as db:
            db.execute(
                """
                UPDATE produtos
                SET nome = :nome, descricao = :descricao, preco = :preco,
                    estoque = :estoque, categoria = :categoria
                WHERE id = :produto_id
                """,
                {**produto, "produto_id": produto_id},
            )

    def desativar(self, produto_id):
        with self._conexao() as db:
            db.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))

    def baixar_estoque(self, produto_id, quantidade):
        """Retorna False se o estoque não cobre a quantidade. Quem chama controla a transação."""
        resultado = self._conexao().execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade),
        )
        return resultado.rowcount > 0
