import logging

VERSAO = "1.0.0"
AMBIENTE = "producao"

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, manutencao, settings):
        self._manutencao = manutencao
        self._settings = settings

    def inicio(self):
        return {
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
        }, 200

    def saude(self):
        try:
            contagens = self._manutencao.contar_registros()
        except Exception:
            # Esta rota tem formato de erro próprio, por isso não usa o tratamento central.
            logger.exception("falha na verificação de saúde")
            return {"status": "erro", "detalhes": "Erro interno do servidor"}, 500
        return {
            "status": "ok",
            "database": "connected",
            "counts": contagens,
            "versao": VERSAO,
            "ambiente": AMBIENTE,
            "db_path": self._settings.database_path,
            "debug": self._settings.debug,
        }, 200
