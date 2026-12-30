import logging

from flask import jsonify, request

from src.errors import NaoEncontrado
from src.validators.produto_validator import validar_busca, validar_produto
from src.views.serializers import serializar_produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produto_model):
        self._produtos = produto_model

    def listar(self):
        produtos = [serializar_produto(produto) for produto in self._produtos.listar()]
        return jsonify({"dados": produtos, "sucesso": True}), 200

    def buscar(self):
        filtros = validar_busca(request.args)
        produtos = [serializar_produto(produto) for produto in self._produtos.buscar(**filtros)]
        return jsonify({"dados": produtos, "total": len(produtos), "sucesso": True}), 200

    def detalhar(self, produto_id):
        produto = self._produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NaoEncontrado("Produto não encontrado", sucesso=False)
        return jsonify({"dados": serializar_produto(produto), "sucesso": True}), 200

    def criar(self):
        produto_id = self._produtos.criar(validar_produto(request.get_json()))
        logger.info("Produto criado: id=%s", produto_id)
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    def atualizar(self, produto_id):
        dados = request.get_json()
        self._exigir_existente(produto_id)
        self._produtos.atualizar(produto_id, validar_produto(dados))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    def deletar(self, produto_id):
        self._exigir_existente(produto_id)
        self._produtos.desativar(produto_id)
        logger.info("Produto deletado: id=%s", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    def _exigir_existente(self, produto_id):
        if self._produtos.buscar_por_id(produto_id) is None:
            raise NaoEncontrado("Produto não encontrado")
