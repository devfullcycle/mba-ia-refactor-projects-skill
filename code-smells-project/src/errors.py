"""Erros de domínio. O status HTTP de cada um é definido no error_handler."""


class ErroDaAplicacao(Exception):
    def __init__(self, mensagem, **campos_extras):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.campos_extras = campos_extras


class DadosInvalidos(ErroDaAplicacao):
    pass


class NaoAutenticado(ErroDaAplicacao):
    pass


class AcessoNegado(ErroDaAplicacao):
    pass


class NaoEncontrado(ErroDaAplicacao):
    pass


class Conflito(ErroDaAplicacao):
    pass
