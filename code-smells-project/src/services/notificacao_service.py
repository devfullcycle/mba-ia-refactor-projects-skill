"""Notificações simuladas: hoje só registram no log, sem integração externa."""
import logging

logger = logging.getLogger(__name__)


class NotificacaoService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("Email: pedido %s criado para o usuário %s", pedido_id, usuario_id)
        logger.info("SMS: pedido %s recebido", pedido_id)
        logger.info("Push: novo pedido %s no sistema", pedido_id)

    def pedido_aprovado(self, pedido_id):
        logger.info("Pedido %s aprovado: preparar envio", pedido_id)

    def pedido_cancelado(self, pedido_id):
        logger.info("Pedido %s cancelado: devolver estoque", pedido_id)
