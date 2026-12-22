from models.conexao import numero_sql

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
SELECT_PRODUTO = "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos"


def _serializar(linha):
    return {campo: linha[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, obter_conexao):
        self._obter_conexao = obter_conexao

    def listar(self):
        return self.buscar()

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        filtros, parametros = [], []
        if termo:
            filtros.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%"] * 2
        if categoria:
            filtros.append("categoria = ?")
            parametros.append(categoria)
        if preco_min:
            filtros.append("preco >= ?")
            parametros.append(numero_sql(preco_min))
        if preco_max:
            filtros.append("preco <= ?")
            parametros.append(numero_sql(preco_max))
        onde = " WHERE " + " AND ".join(filtros) if filtros else ""
        linhas = self._obter_conexao().execute(SELECT_PRODUTO + onde + " ORDER BY id", parametros)
        return [_serializar(linha) for linha in linhas]

    def buscar_por_id(self, produto_id):
        linha = self._obter_conexao().execute(
            SELECT_PRODUTO + " WHERE id = ?", (numero_sql(produto_id),)
        ).fetchone()
        return _serializar(linha) if linha else None

    def criar(self, produto):
        with self._obter_conexao() as conexao:
            return conexao.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                self._valores(produto),
            ).lastrowid

    def atualizar(self, produto_id, produto):
        with self._obter_conexao() as conexao:
            conexao.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (*self._valores(produto), numero_sql(produto_id)),
            )

    def deletar(self, produto_id):
        with self._obter_conexao() as conexao:
            conexao.execute("DELETE FROM produtos WHERE id = ?", (numero_sql(produto_id),))

    def baixar_estoque(self, produto_id, quantidade):
        """Reduz o estoque só se houver saldo. Participa da transação de quem chama."""
        quantidade = numero_sql(quantidade)
        cursor = self._obter_conexao().execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, numero_sql(produto_id), quantidade),
        )
        return cursor.rowcount > 0

    @staticmethod
    def _valores(produto):
        return (
            produto["nome"],
            produto["descricao"],
            numero_sql(produto["preco"]),
            numero_sql(produto["estoque"]),
            produto["categoria"],
        )
