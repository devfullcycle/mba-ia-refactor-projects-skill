from src.errors import DadosInvalidos, NaoEncontrado
from src.models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO


def calcular_total(itens_com_preco):
    return sum(preco * quantidade for _, quantidade, preco in itens_com_preco)


class PedidoService:
    def __init__(self, pedido_model, produto_model, usuario_model, notificacao_service, transacao):
        self._pedidos = pedido_model
        self._produtos = produto_model
        self._usuarios = usuario_model
        self._notificacoes = notificacao_service
        self._transacao = transacao

    def criar(self, usuario_id, itens):
        with self._transacao():
            if self._usuarios.buscar_por_id(usuario_id) is None:
                raise DadosInvalidos("Usuário não encontrado", sucesso=False)

            itens_com_preco = self._baixar_estoque(itens)
            total = calcular_total(itens_com_preco)
            pedido_id = self._pedidos.criar(usuario_id, total)
            for produto_id, quantidade, preco in itens_com_preco:
                self._pedidos.adicionar_item(pedido_id, produto_id, quantidade, preco)

        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def _baixar_estoque(self, itens):
        itens_com_preco = []
        for item in itens:
            produto = self._produtos.buscar_por_id(item["produto_id"])
            if produto is None:
                raise DadosInvalidos(f"Produto {item['produto_id']} não encontrado", sucesso=False)
            if not self._produtos.baixar_estoque(produto["id"], item["quantidade"]):
                raise DadosInvalidos(f"Estoque insuficiente para {produto['nome']}", sucesso=False)
            itens_com_preco.append((produto["id"], item["quantidade"], produto["preco"]))
        return itens_com_preco

    def atualizar_status(self, pedido_id, status):
        if not self._pedidos.atualizar_status(pedido_id, status):
            raise NaoEncontrado("Pedido não encontrado")
        if status == STATUS_APROVADO:
            self._notificacoes.pedido_aprovado(pedido_id)
        elif status == STATUS_CANCELADO:
            self._notificacoes.pedido_cancelado(pedido_id)
