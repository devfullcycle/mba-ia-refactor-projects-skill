import logging

from src.utils.errors import ConflictError, IntegridadeError, NotFoundError

logger = logging.getLogger(__name__)


class ProdutoService:
    def __init__(self, produtos, transacao):
        self._produtos = produtos
        self._transacao = transacao

    def listar(self, paginacao):
        return self._produtos.listar(paginacao)

    def pesquisar(self, termo, categoria, preco_min, preco_max, paginacao):
        # Contrato da API: filtro vazio ou igual a zero é ignorado.
        return self._produtos.pesquisar(
            termo, categoria or None, preco_min or None, preco_max or None, paginacao
        )

    def obter(self, produto_id):
        produto = self._produtos.buscar(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado")
        return produto

    def criar(self, dados):
        with self._transacao():
            produto_id = self._produtos.inserir(dados)
        logger.info("Produto %s criado", produto_id)
        return produto_id

    def atualizar(self, produto_id, dados):
        with self._transacao():
            if not self._produtos.atualizar(produto_id, dados):
                raise NotFoundError("Produto não encontrado")

    def excluir(self, produto_id):
        try:
            with self._transacao():
                if not self._produtos.excluir(produto_id):
                    raise NotFoundError("Produto não encontrado")
        except IntegridadeError as erro:
            raise ConflictError("Produto possui pedidos vinculados e não pode ser excluído") from erro
        logger.info("Produto %s excluído", produto_id)
