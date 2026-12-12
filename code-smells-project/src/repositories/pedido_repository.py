from src.models.pedido_model import (
    STATUS_APROVADO,
    STATUS_CANCELADO,
    STATUS_PENDENTE,
    ItemPedido,
    Pedido,
    ResumoVendas,
)
from src.utils.paginacao import TUDO


class PedidoRepository:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self, usuario_id=None, paginacao=TUDO):
        """Pedidos com seus itens em uma única consulta; filtra por usuário quando informado."""
        linhas = self._get_db().execute(
            """
            SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
                   i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
            FROM (
                SELECT id, usuario_id, status, total, criado_em
                FROM pedidos
                WHERE :usuario_id IS NULL OR usuario_id = :usuario_id
                ORDER BY id
                LIMIT :limite OFFSET :deslocamento
            ) p
            LEFT JOIN itens_pedido i ON i.pedido_id = p.id
            LEFT JOIN produtos pr ON pr.id = i.produto_id
            ORDER BY p.id, i.id
            """,
            {
                "usuario_id": usuario_id,
                "limite": paginacao.limite,
                "deslocamento": paginacao.deslocamento,
            },
        )
        pedidos = {}
        for linha in linhas:
            pedido = pedidos.get(linha["id"])
            if pedido is None:
                pedido = pedidos[linha["id"]] = Pedido(
                    linha["id"], linha["usuario_id"], linha["status"], linha["total"], linha["criado_em"]
                )
            if linha["produto_id"] is not None:
                pedido.itens.append(
                    ItemPedido(
                        linha["produto_id"], linha["produto_nome"], linha["quantidade"], linha["preco_unitario"]
                    )
                )
        return list(pedidos.values())

    def inserir(self, usuario_id, status, total, itens):
        db = self._get_db()
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)", (usuario_id, status, total)
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, item.produto_id, item.quantidade, item.preco_unitario) for item in itens],
        )
        return pedido_id

    def atualizar_status(self, pedido_id, status):
        cursor = self._get_db().execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
        return cursor.rowcount == 1

    def resumo_vendas(self):
        linha = self._get_db().execute(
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
        return ResumoVendas(**linha)
