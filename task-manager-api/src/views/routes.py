from datetime import datetime

from flask import Blueprint, current_app, g, jsonify, request

from src.middlewares.auth import admin_required, gerar_token
from src.views import serializers


def criar_rotas(auth, tasks, users, categories, reports, login_required):
    """Todas as rotas da API. Recebe os controllers e o decorator de login já montados."""
    bp = Blueprint("api", __name__)
    _rotas_sistema(bp)
    _rotas_tasks(bp, tasks, reports, login_required)
    _rotas_users(bp, auth, users, login_required)
    _rotas_categories(bp, categories, login_required)
    _rotas_reports(bp, reports, login_required)
    return bp


def _rotas_sistema(bp):
    @bp.get("/")
    def index():
        return jsonify(message="Task Manager API", version=current_app.config["APP_VERSION"])

    @bp.get("/health")
    def health():
        return jsonify(status="ok", timestamp=str(datetime.now()))


def _rotas_tasks(bp, tasks, reports, login_required):
    @bp.get("/tasks")
    @login_required
    def listar_tasks():
        return jsonify([serializers.task_listada(task) for task in tasks.listar(request.args)])

    @bp.get("/tasks/<int:task_id>")
    def obter_task(task_id):
        return jsonify(serializers.task_detalhada(tasks.obter(task_id)))

    @bp.get("/tasks/search")
    def pesquisar_tasks():
        return jsonify([serializers.task(task) for task in tasks.pesquisar(request.args)])

    @bp.get("/tasks/stats")
    def estatisticas_tasks():
        return jsonify(reports.estatisticas())

    @bp.post("/tasks")
    @login_required
    def criar_task():
        return jsonify(serializers.task(tasks.criar(request.get_json()))), 201

    @bp.put("/tasks/<int:task_id>")
    @login_required
    def atualizar_task(task_id):
        return jsonify(serializers.task(tasks.atualizar(task_id, request.get_json())))

    @bp.delete("/tasks/<int:task_id>")
    @login_required
    def excluir_task(task_id):
        tasks.excluir(task_id)
        return jsonify(message="Task deletada com sucesso")


def _rotas_users(bp, auth, users, login_required):
    @bp.post("/login")
    def login():
        user = auth.login(request.get_json())
        return jsonify(
            message="Login realizado com sucesso",
            user=serializers.user(user),
            token=gerar_token(user.id),
        )

    @bp.get("/users")
    @login_required
    def listar_users():
        return jsonify(
            [
                {**serializers.user(user), "task_count": quantidade}
                for user, quantidade in users.listar(request.args)
            ]
        )

    @bp.get("/users/<int:user_id>")
    @login_required
    def obter_user(user_id):
        user = users.obter(user_id)
        tasks = users.listar_tasks(user_id, request.args)
        return jsonify({**serializers.user(user), "tasks": [serializers.task(task) for task in tasks]})

    @bp.get("/users/<int:user_id>/tasks")
    @login_required
    def listar_tasks_do_user(user_id):
        tasks = users.listar_tasks(user_id, request.args)
        return jsonify([serializers.task_do_usuario(task) for task in tasks])

    @bp.post("/users")
    def criar_user():
        return jsonify(serializers.user(users.criar(request.get_json()))), 201

    @bp.put("/users/<int:user_id>")
    @login_required
    def atualizar_user(user_id):
        user = users.atualizar(user_id, request.get_json(), g.usuario_atual)
        return jsonify(serializers.user(user))

    @bp.delete("/users/<int:user_id>")
    @admin_required
    def excluir_user(user_id):
        users.excluir(user_id)
        return jsonify(message="Usuário deletado com sucesso")


def _rotas_categories(bp, categories, login_required):
    @bp.get("/categories")
    def listar_categories():
        return jsonify(
            [
                {**serializers.category(category), "task_count": quantidade}
                for category, quantidade in categories.listar(request.args)
            ]
        )

    @bp.post("/categories")
    @login_required
    def criar_category():
        return jsonify(serializers.category(categories.criar(request.get_json()))), 201

    @bp.put("/categories/<int:category_id>")
    @login_required
    def atualizar_category(category_id):
        category = categories.atualizar(category_id, request.get_json())
        return jsonify(serializers.category(category))

    @bp.delete("/categories/<int:category_id>")
    @login_required
    def excluir_category(category_id):
        categories.excluir(category_id)
        return jsonify(message="Categoria deletada")


def _rotas_reports(bp, reports, login_required):
    @bp.get("/reports/summary")
    @login_required
    def relatorio_resumo():
        return jsonify(reports.resumo())

    @bp.get("/reports/user/<int:user_id>")
    @login_required
    def relatorio_do_user(user_id):
        return jsonify(reports.por_usuario(user_id))
