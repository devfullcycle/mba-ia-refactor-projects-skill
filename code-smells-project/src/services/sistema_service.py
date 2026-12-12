import logging

logger = logging.getLogger(__name__)


class SistemaService:
    def __init__(self, sistema, transacao):
        self._sistema = sistema
        self._transacao = transacao

    def contagens(self):
        return self._sistema.contagens()

    def resetar_banco(self):
        with self._transacao():
            self._sistema.apagar_tudo()
        logger.warning("Banco de dados resetado")

    def executar_query(self, sql):
        """Devolve as linhas de uma consulta, ou None quando o comando não é de leitura."""
        with self._transacao():
            linhas = self._sistema.executar_sql(sql)
        logger.warning("Query administrativa executada")
        return linhas if sql.strip().upper().startswith("SELECT") else None
