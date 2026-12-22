"""Operações administrativas e de diagnóstico sobre o banco inteiro."""
import sqlite3

COLUNA_SENHA = "senha"


def _le_senha(acao, tabela, coluna):
    return acao == sqlite3.SQLITE_READ and tabela.lower() == "usuarios" and coluna.lower() == COLUNA_SENHA


def _ocultar_senha(acao, tabela, coluna, _banco, _origem):
    """Faz a leitura de usuarios.senha devolver NULL, mesmo com apelido ou expressão."""
    return sqlite3.SQLITE_IGNORE if _le_senha(acao, tabela, coluna) else sqlite3.SQLITE_OK


def _recusar_copia_de_senha(acao, tabela, coluna, _banco, _origem):
    """Recusa a escrita que lê usuarios.senha: com NULL, ela poderia apagar os hashes."""
    return sqlite3.SQLITE_DENY if _le_senha(acao, tabela, coluna) else sqlite3.SQLITE_OK


class ManutencaoModel:
    def __init__(self, obter_conexao):
        self._obter_conexao = obter_conexao

    def contar_registros(self):
        linha = self._obter_conexao().execute(
            "SELECT (SELECT COUNT(*) FROM produtos) AS produtos,"
            " (SELECT COUNT(*) FROM usuarios) AS usuarios,"
            " (SELECT COUNT(*) FROM pedidos) AS pedidos"
        ).fetchone()
        return dict(linha)

    def apagar_dados(self):
        with self._obter_conexao() as conexao:
            conexao.execute("DELETE FROM itens_pedido")
            conexao.execute("DELETE FROM pedidos")
            conexao.execute("DELETE FROM produtos")
            conexao.execute("DELETE FROM usuarios")

    def consultar(self, sql):
        conexao = self._obter_conexao()
        conexao.set_authorizer(_ocultar_senha)
        try:
            linhas = conexao.execute(sql).fetchall()
        finally:
            conexao.set_authorizer(None)
        return [
            {coluna: linha[coluna] for coluna in linha.keys() if coluna.lower() != COLUNA_SENHA}
            for linha in linhas
        ]

    def executar(self, sql):
        conexao = self._obter_conexao()
        conexao.set_authorizer(_recusar_copia_de_senha)
        try:
            with conexao:
                conexao.execute(sql)
        finally:
            conexao.set_authorizer(None)
