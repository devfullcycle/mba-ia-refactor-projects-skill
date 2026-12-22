import logging

from controllers.validacao import validar_preco_busca, validar_produto
from errors import NaoEncontrado

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produtos):
        self._produtos = produtos

    def listar(self):
        return {"dados": self._produtos.listar(), "sucesso": True}, 200

    def buscar_por_id(self, produto_id):
        produto = self._obter(produto_id, informa_sucesso=True)
        return {"dados": produto, "sucesso": True}, 200

    def buscar(self, termo, categoria, preco_min, preco_max):
        resultados = self._produtos.buscar(
            termo, categoria, validar_preco_busca(preco_min), validar_preco_busca(preco_max)
        )
        return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200

    def criar(self, dados):
        produto_id = self._produtos.criar(validar_produto(dados, novo=True))
        logger.info("produto criado id=%s", produto_id)
        return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201

    def atualizar(self, produto_id, dados):
        self._obter(produto_id)
        self._produtos.atualizar(produto_id, validar_produto(dados, novo=False))
        return {"sucesso": True, "mensagem": "Produto atualizado"}, 200

    def deletar(self, produto_id):
        self._obter(produto_id)
        self._produtos.deletar(produto_id)
        logger.info("produto deletado id=%s", produto_id)
        return {"sucesso": True, "mensagem": "Produto deletado"}, 200

    def _obter(self, produto_id, informa_sucesso=False):
        produto = self._produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NaoEncontrado("Produto não encontrado", informa_sucesso)
        return produto
