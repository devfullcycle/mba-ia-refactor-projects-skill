from src.errors import DadosInvalidos
from src.models.produto_model import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS
from src.validators.comum import exigir_corpo, ler_inteiro, ler_numero, ler_texto

TAMANHO_MINIMO_NOME = 2
TAMANHO_MAXIMO_NOME = 200

CAMPOS_OBRIGATORIOS = (
    ("nome", "Nome é obrigatório"),
    ("preco", "Preço é obrigatório"),
    ("estoque", "Estoque é obrigatório"),
)


def _ler_preco(valor):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise DadosInvalidos("Preço deve ser um número")
    return ler_numero(valor, "Preço deve ser um número")


def validar_produto(dados):
    dados = exigir_corpo(dados)
    for campo, mensagem in CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            raise DadosInvalidos(mensagem)

    nome = ler_texto(dados["nome"], "Nome deve ser um texto")
    descricao = ler_texto(dados.get("descricao", ""), "Descrição deve ser um texto")
    preco = _ler_preco(dados["preco"])
    estoque = ler_inteiro(dados["estoque"], "Estoque deve ser um número inteiro")
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if preco < 0:
        raise DadosInvalidos("Preço não pode ser negativo")
    if estoque < 0:
        raise DadosInvalidos("Estoque não pode ser negativo")
    if len(nome) < TAMANHO_MINIMO_NOME:
        raise DadosInvalidos("Nome muito curto")
    if len(nome) > TAMANHO_MAXIMO_NOME:
        raise DadosInvalidos("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise DadosInvalidos(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def validar_busca(parametros):
    preco_min = parametros.get("preco_min")
    preco_max = parametros.get("preco_max")
    return {
        "termo": parametros.get("q"),
        "categoria": parametros.get("categoria"),
        "preco_min": ler_numero(preco_min, "preco_min deve ser um número") if preco_min else None,
        "preco_max": ler_numero(preco_max, "preco_max deve ser um número") if preco_max else None,
    }
