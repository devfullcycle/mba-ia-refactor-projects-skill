import logging

from src.models.user_model import ROLE_USER, User
from src.utils.errors import ConflictError, ForbiddenError, NotFoundError

logger = logging.getLogger(__name__)

CAMPOS_SOMENTE_ADMIN = ("role", "active")


class UserService:
    def __init__(self, users, tasks, auth, transacao):
        self._users = users
        self._tasks = tasks
        self._auth = auth
        self._transacao = transacao

    def listar_com_contagem(self, paginacao=None):
        """Pares (usuário, quantidade de tasks)."""
        contagem = self._tasks.contar_por_usuario()
        return [(user, contagem.get(user.id, 0)) for user in self._users.listar(paginacao)]

    def obter(self, user_id):
        user = self._users.buscar(user_id)
        if user is None:
            raise NotFoundError("Usuário não encontrado")
        return user

    def listar_tasks(self, user_id, paginacao=None):
        self.obter(user_id)
        return self._tasks.listar_por_usuario(user_id, paginacao)

    def criar(self, dados):
        """Cadastro público: o papel é sempre o padrão, qualquer que seja o informado."""
        with self._transacao():
            self._validar_email_livre(dados["email"])
            user = User(
                name=dados["name"],
                email=dados["email"],
                password=self._auth.gerar_hash(dados["password"]),
                role=ROLE_USER,
            )
            self._users.adicionar(user)
        logger.info("Usuário criado: %s", user.id)
        return user

    def atualizar(self, user_id, dados, solicitante):
        if not solicitante.is_admin():
            if solicitante.id != user_id:
                raise ForbiddenError("Sem permissão para alterar este usuário")
            dados = {k: v for k, v in dados.items() if k not in CAMPOS_SOMENTE_ADMIN}

        with self._transacao():
            user = self.obter(user_id)
            if "email" in dados:
                self._validar_email_livre(dados["email"], user_id)
            if "password" in dados:
                dados = {**dados, "password": self._auth.gerar_hash(dados["password"])}
            for campo, valor in dados.items():
                setattr(user, campo, valor)
        logger.info("Usuário atualizado: %s", user_id)
        return user

    def excluir(self, user_id):
        """As tasks do usuário são excluídas junto (ON DELETE CASCADE)."""
        with self._transacao():
            self._users.remover(self.obter(user_id))
        logger.info("Usuário deletado: %s", user_id)

    def _validar_email_livre(self, email, user_id=None):
        existente = self._users.buscar_por_email(email)
        if existente and existente.id != user_id:
            raise ConflictError("Email já cadastrado")
