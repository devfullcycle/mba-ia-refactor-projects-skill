from src.views.converters import IdConverter


def registrar_rotas(app, controllers, auth):
    app.url_map.converters["id"] = IdConverter
    _registrar_sistema(app, controllers["sistema"], auth)
    _registrar_produtos(app, controllers["produto"], auth)
    _registrar_usuarios(app, controllers["usuario"], controllers["auth"], auth)
    _registrar_pedidos(app, controllers["pedido"], auth)
    _registrar_relatorios(app, controllers["relatorio"], auth)


def _registrar_sistema(app, sistema, auth):
    app.add_url_rule("/", "index", sistema.index, methods=["GET"])
    app.add_url_rule("/health", "health_check", sistema.health, methods=["GET"])
    app.add_url_rule(
        "/admin/reset-db", "reset_database", auth.exigir_admin(sistema.resetar_banco), methods=["POST"]
    )


def _registrar_produtos(app, produto, auth):
    item = "/produtos/<id:produto_id>"
    app.add_url_rule("/produtos", "listar_produtos", produto.listar, methods=["GET"])
    app.add_url_rule("/produtos/busca", "buscar_produtos", produto.buscar, methods=["GET"])
    app.add_url_rule(item, "buscar_produto", produto.detalhar, methods=["GET"])
    app.add_url_rule("/produtos", "criar_produto", auth.exigir_admin(produto.criar), methods=["POST"])
    app.add_url_rule(item, "atualizar_produto", auth.exigir_admin(produto.atualizar), methods=["PUT"])
    app.add_url_rule(item, "deletar_produto", auth.exigir_admin(produto.deletar), methods=["DELETE"])


def _registrar_usuarios(app, usuario, autenticacao, auth):
    app.add_url_rule("/usuarios", "listar_usuarios", auth.exigir_admin(usuario.listar), methods=["GET"])
    app.add_url_rule(
        "/usuarios/<id:usuario_id>", "buscar_usuario", auth.exigir_login(usuario.detalhar), methods=["GET"]
    )
    app.add_url_rule("/usuarios", "criar_usuario", usuario.criar, methods=["POST"])
    app.add_url_rule("/login", "login", autenticacao.login, methods=["POST"])


def _registrar_pedidos(app, pedido, auth):
    app.add_url_rule("/pedidos", "criar_pedido", auth.exigir_login(pedido.criar), methods=["POST"])
    app.add_url_rule("/pedidos", "listar_todos_pedidos", auth.exigir_admin(pedido.listar), methods=["GET"])
    app.add_url_rule(
        "/pedidos/usuario/<id:usuario_id>",
        "listar_pedidos_usuario",
        auth.exigir_login(pedido.listar_por_usuario),
        methods=["GET"],
    )
    app.add_url_rule(
        "/pedidos/<id:pedido_id>/status",
        "atualizar_status_pedido",
        auth.exigir_admin(pedido.atualizar_status),
        methods=["PUT"],
    )


def _registrar_relatorios(app, relatorio, auth):
    app.add_url_rule(
        "/relatorios/vendas", "relatorio_vendas", auth.exigir_admin(relatorio.vendas), methods=["GET"]
    )
