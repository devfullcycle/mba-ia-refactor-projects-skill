from flask import Flask
from flask_cors import CORS

from src.controllers.auth_controller import AuthController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.database.connection import Database
from src.database.schema import criar_tabelas
from src.database.seed import popular_banco
from src.middlewares.auth import AuthMiddleware
from src.middlewares.error_handler import registrar_error_handlers
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.sistema_model import SistemaModel
from src.models.usuario_model import UsuarioModel
from src.services.auth_service import AuthService
from src.services.notificacao_service import NotificacaoService
from src.services.pedido_service import PedidoService
from src.services.relatorio_service import RelatorioService
from src.views.routes import registrar_rotas


def create_app(settings):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["DEBUG"] = settings.debug
    if settings.cors_origins:
        CORS(app, origins=settings.cors_origins)

    database = Database(settings.database_path)
    database.init_app(app)
    with app.app_context():
        criar_tabelas(database.conexao())
        popular_banco(database.conexao())

    _montar_rotas(app, database, settings)
    registrar_error_handlers(app)
    return app


def _montar_rotas(app, database, settings):
    produto_model = ProdutoModel(database.conexao)
    usuario_model = UsuarioModel(database.conexao)
    pedido_model = PedidoModel(database.conexao)

    auth_service = AuthService(usuario_model, settings.secret_key)
    pedido_service = PedidoService(
        pedido_model, produto_model, usuario_model, NotificacaoService(), database.transacao
    )

    controllers = {
        "auth": AuthController(auth_service),
        "pedido": PedidoController(pedido_model, pedido_service, auth_service),
        "produto": ProdutoController(produto_model),
        "relatorio": RelatorioController(RelatorioService(pedido_model)),
        "sistema": SistemaController(SistemaModel(database.conexao)),
        "usuario": UsuarioController(usuario_model, auth_service),
    }
    registrar_rotas(app, controllers, AuthMiddleware(auth_service))
