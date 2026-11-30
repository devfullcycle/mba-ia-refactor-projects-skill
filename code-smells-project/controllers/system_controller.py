import logging
from flask import current_app, jsonify
from models.database import reset_all_tables

logger = logging.getLogger(__name__)


class SystemController:
    @staticmethod
    def reset_database():
        """Executa o reset das tabelas apenas quando explicitamente habilitado via flag."""
        if not current_app.config.get("ENABLE_ADMIN_RESET"):
            return jsonify({"erro": "Recurso não encontrado", "sucesso": False}), 404

        reset_all_tables()
        logger.warning("Reset administrativo do banco de dados executado")
        return jsonify({
            "mensagem": "Banco de dados resetado com sucesso",
            "sucesso": True
        }), 200

    @staticmethod
    def query_bloqueada():
        """Bloqueia execução arbitrária de SQL via HTTP (SEC-001)."""
        return jsonify({
            "erro": "Execução arbitrária de queries SQL desativada por motivos de segurança.",
            "sucesso": False
        }), 403
