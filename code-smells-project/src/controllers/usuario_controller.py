from src.controllers.schemas import LOGIN_OBRIGATORIO, LoginSchema, UsuarioSchema, obter_paginacao, validar


class UsuarioController:
    def __init__(self, service):
        self._service = service

    def listar(self, parametros):
        return self._service.listar(obter_paginacao(parametros))

    def obter(self, usuario_id):
        return self._service.obter(usuario_id)

    def criar(self, corpo):
        dados = validar(UsuarioSchema(), corpo)
        return self._service.cadastrar(dados["nome"], dados["email"], dados["senha"])

    def login(self, corpo):
        dados = validar(LoginSchema(), corpo, LOGIN_OBRIGATORIO)
        return self._service.autenticar(dados["email"], dados["senha"])
