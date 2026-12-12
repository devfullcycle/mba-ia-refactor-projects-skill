from src.controllers.schemas import LoginSchema, validar_corpo


class AuthController:
    def __init__(self, service):
        self._service = service

    def login(self, dados):
        dados = validar_corpo(LoginSchema(), dados)
        return self._service.login(dados["email"], dados["password"])
