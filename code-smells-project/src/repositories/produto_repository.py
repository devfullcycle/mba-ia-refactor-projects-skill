import json
import sqlite3

from src.models.produto_model import Produto
from src.utils.errors import IntegridadeError
from src.utils.paginacao import TUDO


class ProdutoRepository:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self, paginacao=TUDO):
        return self.pesquisar(paginacao=paginacao)

    def pesquisar(self, termo="", categoria=None, preco_min=None, preco_max=None, paginacao=TUDO):
        linhas = self._get_db().execute(
            """
            SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em
            FROM produtos
            WHERE (:termo = '' OR nome LIKE '%' || :termo || '%' OR descricao LIKE '%' || :termo || '%')
              AND (:categoria IS NULL OR categoria = :categoria)
              AND (:preco_min IS NULL OR preco >= :preco_min)
              AND (:preco_max IS NULL OR preco <= :preco_max)
            ORDER BY id
            LIMIT :limite OFFSET :deslocamento
            """,
            {
                "termo": termo,
                "categoria": categoria,
                "preco_min": preco_min,
                "preco_max": preco_max,
                "limite": paginacao.limite,
                "deslocamento": paginacao.deslocamento,
            },
        )
        return [Produto(**linha) for linha in linhas]

    def buscar(self, produto_id):
        return self.buscar_varios([produto_id]).get(produto_id)

    def buscar_varios(self, produto_ids):
        """Devolve {id: Produto} com os produtos encontrados, em uma única consulta."""
        linhas = self._get_db().execute(
            """
            SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em
            FROM produtos
            WHERE id IN (SELECT value FROM json_each(?))
            """,
            (json.dumps(produto_ids),),
        )
        return {linha["id"]: Produto(**linha) for linha in linhas}

    def inserir(self, dados):
        cursor = self._get_db().execute(
            """
            INSERT INTO produtos (nome, descricao, preco, estoque, categoria)
            VALUES (:nome, :descricao, :preco, :estoque, :categoria)
            """,
            dados,
        )
        return cursor.lastrowid

    def atualizar(self, produto_id, dados):
        cursor = self._get_db().execute(
            """
            UPDATE produtos
            SET nome = :nome, descricao = :descricao, preco = :preco, estoque = :estoque, categoria = :categoria
            WHERE id = :id
            """,
            {**dados, "id": produto_id},
        )
        return cursor.rowcount == 1

    def excluir(self, produto_id):
        try:
            cursor = self._get_db().execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        except sqlite3.IntegrityError as erro:
            raise IntegridadeError from erro
        return cursor.rowcount == 1

    def baixar_estoque(self, produto_id, quantidade):
        """Baixa o estoque só se houver saldo. Devolve False quando não há."""
        cursor = self._get_db().execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade),
        )
        return cursor.rowcount == 1
