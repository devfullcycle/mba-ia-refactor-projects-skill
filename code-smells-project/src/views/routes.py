"""Todas as rotas da API: método + caminho → controller → resposta JSON."""
from flask import Blueprint, current_app, jsonify, request

from src.middlewares.auth import admin_required
from src.views import serializers

# Limita o id ao maior inteiro do SQLite; acima disso a rota responde 404.
ID = "<int(max=9223372036854775807):{}>"
PRODUTO_ID = ID.format("produto_id")
USUARIO_ID = ID.format("usuario_id")
PEDIDO_ID = ID.format("pedido_id")


def _corpo():
    return request.get_json(silent=True)


def _sucesso(status=200, **campos):
    return jsonify({**campos, "sucesso": True}), status


def criar_rotas(produtos, usuarios, pedidos, relatorios, sistema):
    bp = Blueprint("api", __name__)
    _rotas_produtos(bp, produtos)
    _rotas_usuarios(bp, usuarios)
    _rotas_pedidos(bp, pedidos, relatorios)
    _rotas_sistema(bp, sistema)
    return bp


def _rotas_produtos(bp, produtos):
    @bp.get("/produtos")
    def listar_produtos():
        return _sucesso(dados=[serializers.produto(p) for p in produtos.listar(request.args)])

    @bp.get("/produtos/busca")
    def buscar_produtos():
        dados = [serializers.produto(p) for p in produtos.pesquisar(request.args)]
        return _sucesso(dados=dados, total=len(dados))

    @bp.get(f"/produtos/{PRODUTO_ID}")
    def buscar_produto(produto_id):
        return _sucesso(dados=serializers.produto(produtos.obter(produto_id)))

    @bp.post("/produtos")
    @admin_required
    def criar_produto():
        return _sucesso(201, dados={"id": produtos.criar(_corpo())}, mensagem="Produto criado")

    @bp.put(f"/produtos/{PRODUTO_ID}")
    @admin_required
    def atualizar_produto(produto_id):
        produtos.atualizar(produto_id, _corpo())
        return _sucesso(mensagem="Produto atualizado")

    @bp.delete(f"/produtos/{PRODUTO_ID}")
    @admin_required
    def deletar_produto(produto_id):
        produtos.excluir(produto_id)
        return _sucesso(mensagem="Produto deletado")


def _rotas_usuarios(bp, usuarios):
    @bp.get("/usuarios")
    @admin_required
    def listar_usuarios():
        return _sucesso(dados=[serializers.usuario(u) for u in usuarios.listar(request.args)])

    @bp.get(f"/usuarios/{USUARIO_ID}")
    @admin_required
    def buscar_usuario(usuario_id):
        return _sucesso(dados=serializers.usuario(usuarios.obter(usuario_id)))

    @bp.post("/usuarios")
    def criar_usuario():
        return _sucesso(201, dados={"id": usuarios.criar(_corpo())})

    @bp.post("/login")
    def login():
        return _sucesso(dados=serializers.usuario_autenticado(usuarios.login(_corpo())), mensagem="Login OK")


def _rotas_pedidos(bp, pedidos, relatorios):
    @bp.post("/pedidos")
    def criar_pedido():
        pedido_id, total = pedidos.criar(_corpo())
        return _sucesso(201, dados={"pedido_id": pedido_id, "total": total}, mensagem="Pedido criado com sucesso")

    @bp.get("/pedidos")
    @admin_required
    def listar_todos_pedidos():
        return _sucesso(dados=[serializers.pedido(p) for p in pedidos.listar(request.args)])

    @bp.get(f"/pedidos/usuario/{USUARIO_ID}")
    @admin_required
    def listar_pedidos_usuario(usuario_id):
        return _sucesso(dados=[serializers.pedido(p) for p in pedidos.listar_do_usuario(usuario_id, request.args)])

    @bp.put(f"/pedidos/{PEDIDO_ID}/status")
    @admin_required
    def atualizar_status_pedido(pedido_id):
        pedidos.atualizar_status(pedido_id, _corpo())
        return _sucesso(mensagem="Status atualizado")

    @bp.get("/relatorios/vendas")
    @admin_required
    def relatorio_vendas():
        return _sucesso(dados=serializers.relatorio_vendas(relatorios.vendas()))


def _rotas_sistema(bp, sistema):
    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": current_app.config["APP_VERSION"],
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/health")
    def health_check():
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": sistema.contagens(),
            "versao": current_app.config["APP_VERSION"],
            "ambiente": current_app.config["APP_ENV"],
        })

    @bp.post("/admin/reset-db")
    @admin_required
    def reset_database():
        sistema.resetar_banco()
        return _sucesso(mensagem="Banco de dados resetado")

    @bp.post("/admin/query")
    @admin_required
    def executar_query():
        linhas = sistema.executar_query(_corpo())
        if linhas is None:
            return _sucesso(mensagem="Query executada")
        return _sucesso(dados=linhas)
