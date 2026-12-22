import logging

from controllers.validacao import validar_sql

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, manutencao):
        self._manutencao = manutencao

    def resetar_banco(self):
        self._manutencao.apagar_dados()
        logger.warning("banco de dados resetado")
        return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200

    def executar_query(self, dados):
        sql = validar_sql(dados)
        if sql.strip().upper().startswith("SELECT"):
            return {"dados": self._manutencao.consultar(sql), "sucesso": True}, 200
        self._manutencao.executar(sql)
        return {"mensagem": "Query executada", "sucesso": True}, 200
