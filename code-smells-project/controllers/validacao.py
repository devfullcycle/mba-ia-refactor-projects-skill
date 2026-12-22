"""Validação da entrada.

EntradaInvalida gera 400. TipoInesperado mantém o 500 que a API sempre
devolveu para tipos errados.
"""
from errors import EntradaInvalida, TipoInesperado

TAMANHO_MINIMO_NOME = 2
TAMANHO_MAXIMO_NOME = 200
CATEGORIA_PADRAO = "geral"
CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
STATUS_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
CAMPOS_OBRIGATORIOS_PRODUTO = (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque"))


def _exigir_objeto(dados):
    if not isinstance(dados, dict):
        raise TipoInesperado("objeto JSON esperado")


def _exigir_numero(valor):
    if not isinstance(valor, (int, float)):
        raise TipoInesperado("número esperado")


def _exigir_textos(*valores):
    if not all(isinstance(valor, str) for valor in valores):
        raise TipoInesperado("texto esperado")


def _exigir_corpo(dados):
    if not dados:
        raise EntradaInvalida("Dados inválidos")


def validar_produto(dados, novo):
    """Tamanho do nome e categoria só são conferidos na criação (novo=True)."""
    _exigir_corpo(dados)
    if not isinstance(dados, (dict, list, str)):
        raise TipoInesperado("objeto JSON esperado")
    for campo, rotulo in CAMPOS_OBRIGATORIOS_PRODUTO:
        if campo not in dados:
            raise EntradaInvalida(f"{rotulo} é obrigatório")
    _exigir_objeto(dados)

    produto = {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": dados["preco"],
        "estoque": dados["estoque"],
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
    _exigir_numero(produto["preco"])
    if produto["preco"] < 0:
        raise EntradaInvalida("Preço não pode ser negativo")
    _exigir_numero(produto["estoque"])
    if produto["estoque"] < 0:
        raise EntradaInvalida("Estoque não pode ser negativo")
    if novo:
        _validar_nome_e_categoria(produto["nome"], produto["categoria"])
    _exigir_textos(produto["nome"], produto["descricao"], produto["categoria"])
    return produto


def _validar_nome_e_categoria(nome, categoria):
    if not isinstance(nome, (str, list, dict)):
        raise TipoInesperado("texto esperado")
    if len(nome) < TAMANHO_MINIMO_NOME:
        raise EntradaInvalida("Nome muito curto")
    if len(nome) > TAMANHO_MAXIMO_NOME:
        raise EntradaInvalida("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise EntradaInvalida("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))


def validar_preco_busca(texto):
    if not texto:
        return None
    try:
        return float(texto)
    except ValueError:
        raise TipoInesperado("preço de busca não numérico") from None


def validar_usuario(dados):
    _exigir_corpo(dados)
    _exigir_objeto(dados)
    nome, email, senha = (dados.get(campo, "") for campo in ("nome", "email", "senha"))
    if not nome or not email or not senha:
        raise EntradaInvalida("Nome, email e senha são obrigatórios")
    _exigir_textos(nome, email, senha)
    return nome, email, senha


def validar_login(dados):
    _exigir_objeto(dados)
    email, senha = dados.get("email", ""), dados.get("senha", "")
    if not email or not senha:
        raise EntradaInvalida("Email e senha são obrigatórios")
    _exigir_textos(email, senha)
    return email, senha


def validar_pedido(dados):
    _exigir_corpo(dados)
    _exigir_objeto(dados)
    usuario_id, itens = dados.get("usuario_id"), dados.get("itens", [])
    if not usuario_id:
        raise EntradaInvalida("Usuario ID é obrigatório")
    if not itens:
        raise EntradaInvalida("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise TipoInesperado("lista de itens esperada")
    return usuario_id, itens


def validar_status(dados):
    _exigir_objeto(dados)
    status = dados.get("status", "")
    if status not in STATUS_VALIDOS:
        raise EntradaInvalida("Status inválido")
    return status


def validar_sql(dados):
    _exigir_objeto(dados)
    sql = dados.get("sql", "")
    if not sql:
        raise EntradaInvalida("Query não informada")
    _exigir_textos(sql)
    return sql
