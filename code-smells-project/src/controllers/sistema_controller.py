import logging

from flask import jsonify

logger = logging.getLogger(__name__)

VERSAO = "1.0.0"
AMBIENTE = "producao"


class SistemaController:
    def __init__(self, sistema_model):
        self._sistema = sistema_model

    def index(self):
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    def health(self):
        try:
            contagens = dict(self._sistema.contar_registros())
        except Exception:
            # O health check tem formato de erro próprio, usado por ferramentas de monitoramento.
            logger.exception("Falha no health check")
            return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": contagens,
            "versao": VERSAO,
            "ambiente": AMBIENTE,
        }), 200

    def resetar_banco(self):
        self._sistema.apagar_dados()
        logger.warning("Banco de dados resetado")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
