class SistemaRepository:
    def __init__(self, get_db):
        self._get_db = get_db

    def contagens(self):
        linha = self._get_db().execute(
            """
            SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
            """
        ).fetchone()
        return dict(linha)

    def apagar_tudo(self):
        db = self._get_db()
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")

    def executar_sql(self, sql):
        """Executa SQL livre. Só pode ser alcançado por rota protegida com token de admin."""
        return [dict(linha) for linha in self._get_db().execute(sql)]
