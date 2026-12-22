from models import senha as senhas
from models.conexao import numero_sql

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")
SELECT_USUARIO = "SELECT id, nome, email, tipo, criado_em FROM usuarios"


def _serializar(linha, campos=CAMPOS_PUBLICOS):
    return {campo: linha[campo] for campo in campos}


class UsuarioModel:
    def __init__(self, obter_conexao):
        self._obter_conexao = obter_conexao

    def listar(self):
        linhas = self._obter_conexao().execute(SELECT_USUARIO + " ORDER BY id")
        return [_serializar(linha) for linha in linhas]

    def buscar_por_id(self, usuario_id):
        linha = self._obter_conexao().execute(
            SELECT_USUARIO + " WHERE id = ?", (numero_sql(usuario_id),)
        ).fetchone()
        return _serializar(linha) if linha else None

    def criar(self, nome, email, senha):
        senha_hash = senhas.gerar_hash(senha)
        with self._obter_conexao() as conexao:
            return conexao.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, 'cliente')",
                (nome, email, senha_hash),
            ).lastrowid

    def autenticar(self, email, senha):
        """O email não é único: confere cada cadastro, em ordem de id."""
        linhas = self._obter_conexao().execute(
            "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchall()
        for linha in linhas:
            if senhas.conferir(senha, linha["senha"]):
                return _serializar(linha, CAMPOS_LOGIN)
        return None
