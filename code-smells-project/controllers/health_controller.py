from flask import jsonify
from config.settings import Config
from models.database import check_connection
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel


class HealthController:
    @staticmethod
    def health_check():
        db_ok = check_connection()
        status_code = 200 if db_ok else 503

        return jsonify({
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "unreachable"
        }), status_code

    @staticmethod
    def metrics():
        return jsonify({
            "dados": {
                "produtos": ProdutoModel.contar(),
                "usuarios": UsuarioModel.contar(),
                "pedidos": PedidoModel.contar()
            },
            "sucesso": True
        }), 200

    @staticmethod
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": Config.APP_VERSION,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
                "metrics": "/metrics"
            }
        }), 200
