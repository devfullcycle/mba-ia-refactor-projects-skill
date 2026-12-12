"""Composition root: monta a aplicação e injeta as dependências de cada camada."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config import database, settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.error_handler import register_error_handlers
from src.middlewares.security_headers import register_security_headers
from src.repositories.pedido_repository import PedidoRepository
from src.repositories.produto_repository import ProdutoRepository
from src.repositories.sistema_repository import SistemaRepository
from src.repositories.usuario_repository import UsuarioRepository
from src.services.notificacao_service import NotificacaoService
from src.services.pedido_service import PedidoService
from src.services.produto_service import ProdutoService
from src.services.relatorio_service import RelatorioService
from src.services.sistema_service import SistemaService
from src.services.usuario_service import UsuarioService
from src.views.routes import criar_rotas

logger = logging.getLogger(__name__)


def _montar_rotas():
    get_db, transacao = database.get_db, database.transacao
    produtos = ProdutoRepository(get_db)
    usuarios = UsuarioRepository(get_db)
    pedidos = PedidoRepository(get_db)

    return criar_rotas(
        produtos=ProdutoController(ProdutoService(produtos, transacao)),
        usuarios=UsuarioController(UsuarioService(usuarios, transacao)),
        pedidos=PedidoController(PedidoService(pedidos, produtos, usuarios, NotificacaoService(), transacao)),
        relatorios=RelatorioController(RelatorioService(pedidos)),
        sistema=SistemaController(SistemaService(SistemaRepository(get_db), transacao)),
    )


def create_app(config=None):
    """Cria a aplicação. `config` sobrescreve settings (ex.: banco temporário em testes)."""
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_object(settings)
    app.config.update(config or {})
    CORS(app, origins=app.config["CORS_ORIGINS"])

    database.init_app(app)
    app.register_blueprint(_montar_rotas())
    register_error_handlers(app)
    register_security_headers(app)

    if not app.config["ADMIN_TOKEN"]:
        logger.warning("ADMIN_TOKEN não definido: as rotas administrativas respondem sempre 401")
    return app
