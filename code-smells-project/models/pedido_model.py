from models.conexao import numero_sql, transacao

CAMPOS = ("id", "usuario_id", "status", "total", "criado_em")
PRODUTO_REMOVIDO = "Desconhecido"


class PedidoModel:
    def __init__(self, obter_conexao):
        self._obter_conexao = obter_conexao

    def transacao(self):
        return transacao(self._obter_conexao())

    def inserir(self, usuario_id, total):
        """Participa da transação de quem chama, assim como inserir_item."""
        return self._obter_conexao().execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (numero_sql(usuario_id), numero_sql(total)),
        ).lastrowid

    def inserir_item(self, pedido_id, produto_id, quantidade, preco_unitario):
        self._obter_conexao().execute(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            (pedido_id, numero_sql(produto_id), numero_sql(quantidade), preco_unitario),
        )

    def listar(self, usuario_id=None):
        filtro, parametros = "", ()
        if usuario_id is not None:
            filtro, parametros = " WHERE pedidos.usuario_id = ?", (numero_sql(usuario_id),)
        conexao = self._obter_conexao()

        pedidos = {}
        for linha in conexao.execute(
            "SELECT id, usuario_id, status, total, criado_em FROM pedidos" + filtro + " ORDER BY id", parametros
        ):
            pedidos[linha["id"]] = {**{campo: linha[campo] for campo in CAMPOS}, "itens": []}

        itens = conexao.execute(
            "SELECT itens.pedido_id, itens.produto_id, itens.quantidade, itens.preco_unitario,"
            " produtos.id AS produto_existente, produtos.nome AS produto_nome"
            " FROM itens_pedido AS itens"
            " JOIN pedidos ON pedidos.id = itens.pedido_id"
            " LEFT JOIN produtos ON produtos.id = itens.produto_id" + filtro + " ORDER BY itens.id",
            parametros,
        )
        for item in itens:
            pedido = pedidos.get(item["pedido_id"])
            if pedido is None:  # pedido criado entre as duas consultas
                continue
            existe = item["produto_existente"] is not None
            pedido["itens"].append({
                "produto_id": item["produto_id"],
                "produto_nome": item["produto_nome"] if existe else PRODUTO_REMOVIDO,
                "quantidade": item["quantidade"],
                "preco_unitario": item["preco_unitario"],
            })
        return list(pedidos.values())

    def atualizar_status(self, pedido_id, status):
        with self._obter_conexao() as conexao:
            conexao.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, numero_sql(pedido_id)))

    def resumir_vendas(self):
        linha = self._obter_conexao().execute(
            "SELECT COUNT(*) AS quantidade, COALESCE(SUM(total), 0) AS faturamento,"
            " COUNT(CASE WHEN status = 'pendente' THEN 1 END) AS pendentes,"
            " COUNT(CASE WHEN status = 'aprovado' THEN 1 END) AS aprovados,"
            " COUNT(CASE WHEN status = 'cancelado' THEN 1 END) AS cancelados"
            " FROM pedidos"
        ).fetchone()
        return dict(linha)
