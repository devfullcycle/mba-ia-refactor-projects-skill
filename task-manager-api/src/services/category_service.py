import logging

from src.models.category_model import Category
from src.utils.errors import NotFoundError

logger = logging.getLogger(__name__)


class CategoryService:
    def __init__(self, categories, tasks, transacao):
        self._categories = categories
        self._tasks = tasks
        self._transacao = transacao

    def listar_com_contagem(self, paginacao=None):
        """Pares (categoria, quantidade de tasks)."""
        contagem = self._tasks.contar_por_categoria()
        return [
            (category, contagem.get(category.id, 0))
            for category in self._categories.listar(paginacao)
        ]

    def obter(self, category_id):
        category = self._categories.buscar(category_id)
        if category is None:
            raise NotFoundError("Categoria não encontrada")
        return category

    def criar(self, dados):
        with self._transacao():
            category = Category(**dados)
            self._categories.adicionar(category)
        logger.info("Categoria criada: %s", category.id)
        return category

    def atualizar(self, category_id, dados):
        with self._transacao():
            category = self.obter(category_id)
            for campo, valor in dados.items():
                setattr(category, campo, valor)
        logger.info("Categoria atualizada: %s", category_id)
        return category

    def excluir(self, category_id):
        """As tasks da categoria continuam existindo, sem categoria (ON DELETE SET NULL)."""
        with self._transacao():
            self._categories.remover(self.obter(category_id))
        logger.info("Categoria deletada: %s", category_id)
