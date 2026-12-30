STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (
    STATUS_PENDENTE,
    STATUS_APROVADO,
    STATUS_ENVIADO,
    STATUS_ENTREGUE,
    STATUS_CANCELADO,
)

NOME_PRODUTO_AUSENTE = "Desconhecido"

CONSULTA_PEDIDOS = """
    SELECT pedidos.id, pedidos.usuario_id, pedidos.status, pedidos.total, pedidos.criado_em,
           itens_pedido.id AS item_id, itens_pedido.produto_id,
           itens_pedido.quantidade, itens_pedido.preco_unitario,
           COALESCE(produtos.nome, :nome_ausente) AS produto_nome
    FROM pedidos
    LEFT JOIN itens_pedido ON itens_pedido.pedido_id = pedidos.id
    LEFT JOIN produtos ON produtos.id = itens_pedido.produto_id
    {filtro}
    ORDER BY pedidos.id, itens_pedido.id
"""


def _agrupar_itens(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.setdefault(
            linha["id"],
            {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            },
        )
        if linha["item_id"] is not None:
            pedido["itens"].append(
                {
                    "produto_id": linha["produto_id"],
                    "produto_nome": linha["produto_nome"],
                    "quantidade": linha["quantidade"],
                    "preco_unitario": linha["preco_unitario"],
                }
            )
    return list(pedidos.values())


class PedidoModel:
    def __init__(self, obter_conexao):
        self._conexao = obter_conexao

    def listar(self):
        return self._consultar()

    def listar_por_usuario(self, usuario_id):
        return self._consultar("WHERE pedidos.usuario_id = :usuario_id", usuario_id=usuario_id)

    def _consultar(self, filtro="", **parametros):
        linhas = self._conexao().execute(
            CONSULTA_PEDIDOS.format(filtro=filtro),
            {"nome_ausente": NOME_PRODUTO_AUSENTE, **parametros},
        ).fetchall()
        return _agrupar_itens(linhas)

    def criar(self, usuario_id, total):
        """Quem chama controla a transação."""
        return self._conexao().execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        ).lastrowid

    def adicionar_item(self, pedido_id, produto_id, quantidade, preco_unitario):
        """Quem chama controla a transação."""
        self._conexao().execute(
            """
            INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
            VALUES (?, ?, ?, ?)
            """,
            (pedido_id, produto_id, quantidade, preco_unitario),
        )

    def atualizar_status(self, pedido_id, status):
        """Retorna False se o pedido não existir."""
        with self._conexao() as db:
            resultado = db.execute(
                "UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)
            )
        return resultado.rowcount > 0

    def resumir_vendas(self):
        return self._conexao().execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
            FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
