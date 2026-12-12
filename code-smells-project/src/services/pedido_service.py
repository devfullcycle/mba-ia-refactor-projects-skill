from src.models.pedido_model import (
    QUANTIDADE_MINIMA,
    STATUS_APROVADO,
    STATUS_CANCELADO,
    STATUS_PENDENTE,
    ItemPedido,
)
from src.utils.errors import BusinessRuleError, NotFoundError


class PedidoService:
    def __init__(self, pedidos, produtos, usuarios, notificacoes, transacao):
        self._pedidos = pedidos
        self._produtos = produtos
        self._usuarios = usuarios
        self._notificacoes = notificacoes
        self._transacao = transacao

    def listar(self, paginacao):
        return self._pedidos.listar(paginacao=paginacao)

    def listar_do_usuario(self, usuario_id, paginacao):
        return self._pedidos.listar(usuario_id, paginacao)

    def criar(self, usuario_id, linhas):
        """Baixa o estoque e grava o pedido em uma única transação. Devolve (pedido_id, total)."""
        with self._transacao():
            if self._usuarios.buscar(usuario_id) is None:
                raise BusinessRuleError("Usuário não encontrado")
            catalogo = self._produtos.buscar_varios([linha["produto_id"] for linha in linhas])
            itens = [self._reservar(catalogo, linha["produto_id"], linha["quantidade"]) for linha in linhas]
            total = sum(item.preco_unitario * item.quantidade for item in itens)
            pedido_id = self._pedidos.inserir(usuario_id, STATUS_PENDENTE, total, itens)
        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return pedido_id, total

    def _reservar(self, catalogo, produto_id, quantidade):
        if quantidade < QUANTIDADE_MINIMA:
            raise BusinessRuleError("Quantidade deve ser maior que zero")
        produto = catalogo.get(produto_id)
        if produto is None:
            raise BusinessRuleError(f"Produto {produto_id} não encontrado")
        if not produto.tem_estoque(quantidade) or not self._produtos.baixar_estoque(produto_id, quantidade):
            raise BusinessRuleError(f"Estoque insuficiente para {produto.nome}")
        return ItemPedido(produto_id, produto.nome, quantidade, produto.preco)

    def atualizar_status(self, pedido_id, status):
        with self._transacao():
            if not self._pedidos.atualizar_status(pedido_id, status):
                raise NotFoundError("Pedido não encontrado")
        if status == STATUS_APROVADO:
            self._notificacoes.pedido_aprovado(pedido_id)
        elif status == STATUS_CANCELADO:
            self._notificacoes.pedido_cancelado(pedido_id)
