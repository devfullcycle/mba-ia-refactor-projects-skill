from flask import jsonify, request
from middlewares.error_handler import NotFoundError, ValidationError
from models.produto_model import ProdutoModel
from .validators import validar_payload_produto


class ProdutoController:
    @staticmethod
    def listar_produtos():
        produtos = ProdutoModel.listar_todos()
        return jsonify({"dados": produtos, "sucesso": True}), 200

    @staticmethod
    def buscar_produto(id):
        produto = ProdutoModel.buscar_por_id(id)
        if not produto:
            raise NotFoundError("Produto não encontrado")
        return jsonify({"dados": produto, "sucesso": True}), 200

    @staticmethod
    def buscar_produtos():
        termo = request.args.get("q", "")
        categoria = request.args.get("categoria", None)
        preco_min = request.args.get("preco_min", None)
        preco_max = request.args.get("preco_max", None)

        try:
            if preco_min is not None:
                preco_min = float(preco_min)
            if preco_max is not None:
                preco_max = float(preco_max)
        except ValueError as exc:
            raise ValidationError("Preço mínimo ou máximo inválido") from exc

        resultados = ProdutoModel.buscar(
            termo=termo,
            categoria=categoria,
            preco_min=preco_min,
            preco_max=preco_max
        )
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @staticmethod
    def criar_produto():
        dados = validar_payload_produto(request.get_json(silent=True))
        produto_id = ProdutoModel.criar(
            dados["nome"],
            dados["descricao"],
            dados["preco"],
            dados["estoque"],
            dados["categoria"]
        )
        return jsonify({
            "dados": {"id": produto_id},
            "sucesso": True,
            "mensagem": "Produto criado"
        }), 201

    @staticmethod
    def atualizar_produto(id):
        produto_existente = ProdutoModel.buscar_por_id(id)
        if not produto_existente:
            raise NotFoundError("Produto não encontrado")

        dados = validar_payload_produto(request.get_json(silent=True))
        ProdutoModel.atualizar(
            id,
            dados["nome"],
            dados["descricao"],
            dados["preco"],
            dados["estoque"],
            dados["categoria"]
        )
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @staticmethod
    def deletar_produto(id):
        produto = ProdutoModel.buscar_por_id(id)
        if not produto:
            raise NotFoundError("Produto não encontrado")

        ProdutoModel.deletar(id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
