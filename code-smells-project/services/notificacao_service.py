"""Notificações simuladas: registram no log o que seria enviado."""
import logging

logger = logging.getLogger(__name__)


class NotificacaoService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("notificação por email, sms e push: pedido=%s criado usuario=%s", pedido_id, usuario_id)

    def status_alterado(self, pedido_id, status):
        if status == "aprovado":
            logger.info("notificação: pedido=%s aprovado, preparar envio", pedido_id)
        elif status == "cancelado":
            logger.info("notificação: pedido=%s cancelado, devolver estoque", pedido_id)
