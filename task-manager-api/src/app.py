"""Composition root: cria as dependências e as injeta nas camadas."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config import database, settings
from src.controllers.auth_controller import AuthController
from src.controllers.category_controller import CategoryController
from src.controllers.report_controller import ReportController
from src.controllers.task_controller import TaskController
from src.controllers.user_controller import UserController
from src.middlewares.auth import criar_login_required
from src.middlewares.error_handler import register_error_handlers
from src.repositories.category_repository import CategoryRepository
from src.repositories.task_repository import TaskRepository
from src.repositories.user_repository import UserRepository
from src.services.auth_service import AuthService
from src.services.category_service import CategoryService
from src.services.notification_service import NotificationService
from src.services.report_service import ReportService
from src.services.task_service import TaskService
from src.services.user_service import UserService
from src.views.routes import criar_rotas

logger = logging.getLogger(__name__)


def create_app():
    logging.basicConfig(
        level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    app = Flask(__name__)
    app.config.from_object(settings)
    if not settings.ADMIN_TOKEN:
        logger.warning("ADMIN_TOKEN não definido: rotas administrativas respondem 401")

    CORS(app, origins=settings.CORS_ORIGINS)
    database.init_app(app)
    app.register_blueprint(_montar_rotas())
    app.after_request(_adicionar_cabecalhos_de_seguranca)
    register_error_handlers(app)
    return app


def _montar_rotas():
    session = database.db.session
    tasks = TaskRepository(session)
    users = UserRepository(session)
    categories = CategoryRepository(session)

    notificacoes = NotificationService(
        host=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        user=settings.SMTP_USER,
        password=settings.SMTP_PASSWORD,
    )
    auth = AuthService(users)
    return criar_rotas(
        auth=AuthController(auth),
        tasks=TaskController(
            TaskService(tasks, users, categories, notificacoes, database.transacao)
        ),
        users=UserController(UserService(users, tasks, auth, database.transacao)),
        categories=CategoryController(CategoryService(categories, tasks, database.transacao)),
        reports=ReportController(ReportService(tasks, users, categories)),
        login_required=criar_login_required(auth.obter_usuario_ativo),
    )


def _adicionar_cabecalhos_de_seguranca(resposta):
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    return resposta
