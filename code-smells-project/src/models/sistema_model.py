class SistemaModel:
    def __init__(self, obter_conexao):
        self._conexao = obter_conexao

    def contar_registros(self):
        return self._conexao().execute(
            """
            SELECT (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
            """
        ).fetchone()

    def apagar_dados(self):
        with self._conexao() as db:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                db.execute(f"DELETE FROM {tabela}")
