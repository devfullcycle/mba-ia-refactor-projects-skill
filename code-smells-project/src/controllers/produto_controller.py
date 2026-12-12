from src.controllers.schemas import BuscaSchema, ProdutoSchema, obter_paginacao, validar, validar_parametros


class ProdutoController:
    def __init__(self, service):
        self._service = service

    def listar(self, parametros):
        return self._service.listar(obter_paginacao(parametros))

    def pesquisar(self, parametros):
        filtros = validar_parametros(BuscaSchema(), parametros)
        return self._service.pesquisar(
            filtros["q"],
            filtros["categoria"],
            filtros["preco_min"],
            filtros["preco_max"],
            obter_paginacao(parametros),
        )

    def obter(self, produto_id):
        return self._service.obter(produto_id)

    def criar(self, corpo):
        return self._service.criar(validar(ProdutoSchema(), corpo))

    def atualizar(self, produto_id, corpo):
        self._service.obter(produto_id)  # contrato: produto inexistente responde 404 antes de validar o corpo
        self._service.atualizar(produto_id, validar(ProdutoSchema(), corpo))

    def excluir(self, produto_id):
        self._service.excluir(produto_id)
