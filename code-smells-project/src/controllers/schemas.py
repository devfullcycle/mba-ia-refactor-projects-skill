"""Schemas de entrada. Entrada inválida vira ValidationError (400)."""
from marshmallow import EXCLUDE, Schema, fields, validate
from marshmallow import ValidationError as ErroDeSchema

from src.models.pedido_model import QUANTIDADE_MINIMA, STATUS_VALIDOS
from src.models.produto_model import (
    CATEGORIA_PADRAO,
    CATEGORIAS_VALIDAS,
    NOME_TAMANHO_MAXIMO,
    NOME_TAMANHO_MINIMO,
)
from src.utils.errors import ValidationError
from src.utils.paginacao import TUDO, Paginacao
from src.utils.senhas import cabe_no_bcrypt

INTEIRO_MAXIMO = 2**63 - 1  # maior inteiro que o SQLite armazena
LIMITE_PADRAO = 50
LIMITE_MAXIMO = 1000
PAGINA_MAXIMA = 1_000_000

DADOS_INVALIDOS = "Dados inválidos"
USUARIO_OBRIGATORIO = "Nome, email e senha são obrigatórios"
LOGIN_OBRIGATORIO = "Email e senha são obrigatórios"
STATUS_INVALIDO = "Status inválido"
SQL_OBRIGATORIO = "Query não informada"
ITENS_OBRIGATORIOS = "Pedido deve ter pelo menos 1 item"
USUARIO_ID_OBRIGATORIO = "Usuario ID é obrigatório"


def _mensagens(obrigatorio, invalido):
    return {"required": obrigatorio, "null": obrigatorio, "invalid": invalido}


def _texto_obrigatorio(mensagem):
    return fields.Str(
        required=True,
        error_messages=_mensagens(mensagem, mensagem),
        validate=validate.Length(min=1, error=mensagem),
    )


def _validar_tamanho_senha(senha):
    if not cabe_no_bcrypt(senha):
        raise ErroDeSchema("Senha muito longa")


class NumeroJson(fields.Float):
    """Número enviado como número no JSON; texto numérico é recusado."""

    def _deserialize(self, value, attr, data, **kwargs):
        if isinstance(value, str):
            raise self.make_error("invalid")
        return super()._deserialize(value, attr, data, **kwargs)


class _Entrada(Schema):
    class Meta:
        unknown = EXCLUDE


class ProdutoSchema(_Entrada):
    nome = fields.Str(
        required=True,
        error_messages=_mensagens("Nome é obrigatório", "Nome inválido"),
        validate=[
            validate.Length(min=NOME_TAMANHO_MINIMO, error="Nome muito curto"),
            validate.Length(max=NOME_TAMANHO_MAXIMO, error="Nome muito longo"),
        ],
    )
    preco = NumeroJson(
        required=True,
        error_messages={**_mensagens("Preço é obrigatório", "Preço inválido"), "special": "Preço inválido"},
        validate=validate.Range(min=0, error="Preço não pode ser negativo"),
    )
    estoque = fields.Int(
        required=True,
        strict=True,
        error_messages=_mensagens("Estoque é obrigatório", "Estoque inválido"),
        validate=[
            validate.Range(min=0, error="Estoque não pode ser negativo"),
            validate.Range(max=INTEIRO_MAXIMO, error="Estoque inválido"),
        ],
    )
    descricao = fields.Str(load_default="", error_messages=_mensagens("Descrição inválida", "Descrição inválida"))
    categoria = fields.Str(
        load_default=CATEGORIA_PADRAO,
        error_messages=_mensagens("Categoria inválida", "Categoria inválida"),
        validate=validate.OneOf(CATEGORIAS_VALIDAS, error=f"Categoria inválida. Válidas: {CATEGORIAS_VALIDAS}"),
    )


class UsuarioSchema(_Entrada):
    nome = _texto_obrigatorio(USUARIO_OBRIGATORIO)
    email = fields.Email(required=True, error_messages=_mensagens(USUARIO_OBRIGATORIO, "Email inválido"))
    senha = fields.Str(
        required=True,
        error_messages=_mensagens(USUARIO_OBRIGATORIO, "Senha inválida"),
        validate=[validate.Length(min=1, error=USUARIO_OBRIGATORIO), _validar_tamanho_senha],
    )


class LoginSchema(_Entrada):
    email = _texto_obrigatorio(LOGIN_OBRIGATORIO)
    senha = _texto_obrigatorio(LOGIN_OBRIGATORIO)


class ItemPedidoSchema(_Entrada):
    produto_id = fields.Int(
        required=True,
        strict=True,
        error_messages=_mensagens("Produto ID é obrigatório", "Produto ID inválido"),
        validate=validate.Range(min=1, max=INTEIRO_MAXIMO, error="Produto ID inválido"),
    )
    quantidade = fields.Int(
        required=True,
        strict=True,
        error_messages=_mensagens("Quantidade é obrigatória", "Quantidade inválida"),
        validate=[
            validate.Range(min=QUANTIDADE_MINIMA, error="Quantidade deve ser maior que zero"),
            validate.Range(max=INTEIRO_MAXIMO, error="Quantidade inválida"),
        ],
    )


class PedidoSchema(_Entrada):
    usuario_id = fields.Int(
        required=True,
        strict=True,
        error_messages=_mensagens(USUARIO_ID_OBRIGATORIO, "Usuario ID inválido"),
        validate=validate.Range(min=1, max=INTEIRO_MAXIMO, error="Usuario ID inválido"),
    )
    itens = fields.List(
        fields.Nested(ItemPedidoSchema, error_messages={"type": "Item inválido"}),
        required=True,
        error_messages=_mensagens(ITENS_OBRIGATORIOS, "Itens inválidos"),
        validate=validate.Length(min=1, error=ITENS_OBRIGATORIOS),
    )


class StatusPedidoSchema(_Entrada):
    status = fields.Str(
        required=True,
        error_messages=_mensagens(STATUS_INVALIDO, STATUS_INVALIDO),
        validate=validate.OneOf(STATUS_VALIDOS, error=STATUS_INVALIDO),
    )


class QuerySchema(_Entrada):
    sql = _texto_obrigatorio(SQL_OBRIGATORIO)


class BuscaSchema(_Entrada):
    q = fields.Str(load_default="")
    categoria = fields.Str(load_default=None)
    preco_min = fields.Float(
        load_default=None,
        error_messages={"invalid": "Preço mínimo inválido", "special": "Preço mínimo inválido"},
    )
    preco_max = fields.Float(
        load_default=None,
        error_messages={"invalid": "Preço máximo inválido", "special": "Preço máximo inválido"},
    )


class PaginacaoSchema(_Entrada):
    page = fields.Int(
        load_default=1,
        error_messages={"invalid": "Página inválida"},
        validate=validate.Range(min=1, max=PAGINA_MAXIMA, error="Página inválida"),
    )
    limit = fields.Int(
        load_default=LIMITE_PADRAO,
        error_messages={"invalid": "Limite inválido"},
        validate=validate.Range(min=1, max=LIMITE_MAXIMO, error=f"Limite deve estar entre 1 e {LIMITE_MAXIMO}"),
    )


def _primeira_mensagem(erros):
    while not isinstance(erros, str):
        erros = next(iter(erros.values() if isinstance(erros, dict) else erros))
    return erros


def _carregar(schema, dados):
    try:
        return schema.load(dados)
    except ErroDeSchema as erro:
        raise ValidationError(_primeira_mensagem(erro.messages), detalhes=erro.messages) from erro


def validar(schema, corpo, mensagem_vazio=DADOS_INVALIDOS):
    """Valida o corpo JSON. Corpo ausente, vazio ou que não é objeto responde com mensagem_vazio."""
    if not isinstance(corpo, dict) or not corpo:
        raise ValidationError(mensagem_vazio if not corpo else DADOS_INVALIDOS)
    return _carregar(schema, corpo)


def validar_parametros(schema, parametros):
    """Valida a query string. Parâmetro vazio equivale a ausente."""
    return _carregar(schema, {nome: valor for nome, valor in parametros.items() if valor != ""})


def obter_paginacao(parametros):
    """Sem page nem limit, a listagem continua completa."""
    if not parametros.get("page") and not parametros.get("limit"):
        return TUDO
    dados = validar_parametros(PaginacaoSchema(), parametros)
    return Paginacao.da_pagina(dados["page"], dados["limit"])
