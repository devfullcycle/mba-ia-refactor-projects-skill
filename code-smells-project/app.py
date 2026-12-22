"""Entry point: monta as camadas e abre a porta."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import HOST, PORTA, Settings
from controllers.admin_controller import AdminController
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.sistema_controller import SistemaController
from controllers.usuario_controller import UsuarioController
from middlewares.error_handler import registrar_erros
from models.conexao import fechar_conexao, obter_conexao
from models.esquema import preparar_banco
from models.manutencao_model import ManutencaoModel
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel
from routes import (
    admin_routes,
    pedido_routes,
    produto_routes,
    relatorio_routes,
    sistema_routes,
    usuario_routes,
)
from services.notificacao_service import NotificacaoService
from services.pedido_service import PedidoService


def create_app(settings):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        DEBUG=settings.debug,
        ADMIN_TOKEN=settings.admin_token,
        DATABASE_PATH=settings.database_path,
    )
    CORS(app)
    registrar_erros(app)
    app.teardown_appcontext(fechar_conexao)
    preparar_banco(settings.database_path)

    produtos = ProdutoModel(obter_conexao)
    usuarios = UsuarioModel(obter_conexao)
    pedidos = PedidoModel(obter_conexao)
    manutencao = ManutencaoModel(obter_conexao)
    pedido_service = PedidoService(pedidos, produtos, NotificacaoService())

    app.register_blueprint(produto_routes.criar_rotas(ProdutoController(produtos)))
    app.register_blueprint(usuario_routes.criar_rotas(UsuarioController(usuarios)))
    app.register_blueprint(pedido_routes.criar_rotas(PedidoController(pedidos, pedido_service)))
    app.register_blueprint(relatorio_routes.criar_rotas(RelatorioController(pedidos)))
    app.register_blueprint(sistema_routes.criar_rotas(SistemaController(manutencao, settings)))
    app.register_blueprint(admin_routes.criar_rotas(AdminController(manutencao)))
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    configuracao = Settings()
    create_app(configuracao).run(host=HOST, port=PORTA, debug=configuracao.debug)
