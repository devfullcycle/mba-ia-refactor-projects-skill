from src.errors import DadosInvalidos
from src.models.pedido_model import STATUS_VALIDOS
from src.validators.comum import exigir_corpo, exigir_objeto, ler_id, ler_inteiro


def _validar_item(item):
    if not isinstance(item, dict):
        raise DadosInvalidos("Item inválido")
    quantidade = ler_inteiro(
        item.get("quantidade"), "Quantidade deve ser um número inteiro positivo"
    )
    if quantidade <= 0:
        raise DadosInvalidos("Quantidade deve ser um número inteiro positivo")
    return {
        "produto_id": ler_id(item.get("produto_id"), "Produto ID inválido"),
        "quantidade": quantidade,
    }


def validar_pedido(dados):
    dados = exigir_corpo(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens")
    if not usuario_id:
        raise DadosInvalidos("Usuario ID é obrigatório")
    if not itens:
        raise DadosInvalidos("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise DadosInvalidos("Itens deve ser uma lista")
    return {
        "usuario_id": ler_id(usuario_id, "Usuario ID inválido"),
        "itens": [_validar_item(item) for item in itens],
    }


def validar_status(dados):
    status = exigir_objeto(dados).get("status")
    if status not in STATUS_VALIDOS:
        raise DadosInvalidos("Status inválido")
    return status
