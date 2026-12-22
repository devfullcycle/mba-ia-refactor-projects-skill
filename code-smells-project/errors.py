"""Erros da aplicação, sem conhecimento de HTTP."""


class ErroDeNegocio(Exception):
    """Falha esperada, com mensagem que pode ser mostrada ao cliente.

    informa_sucesso indica se a resposta inclui também "sucesso": false,
    diferença que já existia entre as rotas.
    """

    def __init__(self, mensagem, informa_sucesso=False):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.informa_sucesso = informa_sucesso


class EntradaInvalida(ErroDeNegocio):
    pass


class NaoEncontrado(ErroDeNegocio):
    pass


class CredencialInvalida(ErroDeNegocio):
    pass


class TipoInesperado(Exception):
    """Entrada com tipo que a API sempre tratou como erro interno (500)."""
