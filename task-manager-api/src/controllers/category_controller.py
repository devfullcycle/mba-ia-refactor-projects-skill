from src.controllers.schemas import CategorySchema, validar_corpo, validar_paginacao


class CategoryController:
    def __init__(self, service):
        self._service = service

    def listar(self, argumentos):
        return self._service.listar_com_contagem(validar_paginacao(argumentos))

    def criar(self, dados):
        return self._service.criar(validar_corpo(CategorySchema(), dados))

    def atualizar(self, category_id, dados):
        dados = validar_corpo(CategorySchema(), dados, parcial=True, aceita_vazio=True)
        return self._service.atualizar(category_id, dados)

    def excluir(self, category_id):
        self._service.excluir(category_id)
