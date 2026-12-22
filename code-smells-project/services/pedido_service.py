from errors import EntradaInvalida, TipoInesperado


def _recusar_por_estoque(nome_produto):
    return EntradaInvalida("Estoque insuficiente para " + nome_produto, informa_sucesso=True)


class PedidoService:
    def __init__(self, pedidos, produtos, notificacoes):
        self._pedidos = pedidos
        self._produtos = produtos
        self._notificacoes = notificacoes

    def criar(self, usuario_id, itens):
        with self._pedidos.transacao():
            conferidos = [self._conferir_item(item) for item in itens]
            # Sem sum(): desde o Python 3.12 ele arredonda de outro jeito e mudaria o total devolvido.
            total = 0
            for produto, _, quantidade in conferidos:
                total += produto["preco"] * quantidade
            pedido_id = self._pedidos.inserir(usuario_id, total)
            for produto, produto_id, quantidade in conferidos:
                self._pedidos.inserir_item(pedido_id, produto_id, quantidade, produto["preco"])
                # O saldo pode ter acabado em um item anterior deste mesmo pedido.
                if not self._produtos.baixar_estoque(produto_id, quantidade):
                    raise _recusar_por_estoque(produto["nome"])
        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def _conferir_item(self, item):
        if not isinstance(item, dict) or "produto_id" not in item:
            raise TipoInesperado("item de pedido sem produto_id")
        produto_id = item["produto_id"]
        produto = self._produtos.buscar_por_id(produto_id)
        if produto is None:
            raise EntradaInvalida(f"Produto {produto_id} não encontrado", informa_sucesso=True)
        quantidade = item.get("quantidade")
        if not isinstance(quantidade, (int, float)):
            raise TipoInesperado("quantidade não numérica")
        if produto["estoque"] < quantidade:
            raise _recusar_por_estoque(produto["nome"])
        return produto, produto_id, quantidade

    def atualizar_status(self, pedido_id, status):
        self._pedidos.atualizar_status(pedido_id, status)
        self._notificacoes.status_alterado(pedido_id, status)
