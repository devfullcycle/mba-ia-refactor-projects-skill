class BaseRepository:
    """Operações comuns. Nunca confirma escritas: a transação é aberta pelo service."""

    model = None

    def __init__(self, session):
        self._session = session

    def buscar(self, entidade_id):
        return self._session.get(self.model, entidade_id)

    def adicionar(self, entidade):
        self._session.add(entidade)

    def remover(self, entidade):
        self._session.delete(entidade)

    def _listar(self, consulta, paginacao=None):
        consulta = consulta.order_by(self.model.id)
        if paginacao:
            consulta = consulta.limit(paginacao["limit"]).offset(
                (paginacao["page"] - 1) * paginacao["limit"]
            )
        return self._session.execute(consulta).scalars().all()
