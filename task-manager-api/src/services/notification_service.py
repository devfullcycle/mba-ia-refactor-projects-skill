import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SEGUNDOS = 10


class NotificationService:
    """Envia notificações por email. Sem host configurado, não envia nada."""

    def __init__(self, host, port, user, password, criar_cliente=smtplib.SMTP):
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._criar_cliente = criar_cliente

    def notificar_task_atribuida(self, user, task):
        if not self._host:
            return
        mensagem = EmailMessage()
        mensagem["Subject"] = " ".join(f"Nova task atribuída: {task.title}".split())
        mensagem["From"] = self._user
        mensagem["To"] = user.email
        mensagem.set_content(
            f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        self._enviar(mensagem, user.id)

    def _enviar(self, mensagem, user_id):
        """Uma falha de email não desfaz a operação que gerou a notificação."""
        try:
            with self._criar_cliente(
                self._host, self._port, timeout=SMTP_TIMEOUT_SEGUNDOS
            ) as cliente:
                cliente.starttls()
                cliente.login(self._user, self._password)
                cliente.send_message(mensagem)
            logger.info("Notificação enviada ao usuário %s", user_id)
        except (smtplib.SMTPException, OSError):
            logger.exception("Falha ao notificar o usuário %s", user_id)
