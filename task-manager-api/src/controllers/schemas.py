"""Validação de entrada. Os textos de erro são os que a API já usava."""
from marshmallow import EXCLUDE, Schema, fields, validate
from marshmallow import ValidationError as SchemaError

from src.models.category_model import COR_PADRAO
from src.models.task_model import (
    PRIORIDADE_MAX,
    PRIORIDADE_MIN,
    PRIORIDADE_PADRAO,
    STATUS_PENDING,
    STATUS_VALIDOS,
    TITULO_MAX,
    TITULO_MIN,
)
from src.models.user_model import ROLES_VALIDOS
from src.utils.errors import ValidationError

SENHA_MIN = 4
SENHA_MAX_BYTES = 72  # limite do bcrypt
PAGINA_TAMANHO_PADRAO = 20
PAGINA_TAMANHO_MAX = 100
ID_MAX = 2**63 - 1  # maior inteiro aceito pelo SQLite

REGEX_EMAIL = r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+\Z"
REGEX_COR = r"^#[0-9a-fA-F]{6}\Z"


def _erros(mensagem, ausente=None):
    return {"required": ausente or mensagem, "null": ausente or mensagem, "invalid": mensagem}


def _nao_vazio(mensagem):
    def validar_texto(valor):
        if not valor.strip():
            raise SchemaError(mensagem)

    return validar_texto


def _cabe_no_bcrypt(senha):
    if len(senha.encode("utf-8")) > SENHA_MAX_BYTES:
        raise SchemaError(f"Senha deve ter no máximo {SENHA_MAX_BYTES} bytes")


def _id(mensagem):
    return fields.Int(
        allow_none=True,
        validate=validate.Range(min=1, max=ID_MAX, error=mensagem),
        error_messages=_erros(mensagem),
    )


class DataOpcional(fields.DateTime):
    """Data AAAA-MM-DD; texto vazio equivale a nulo."""

    def _deserialize(self, value, attr, data, **kwargs):
        return None if value == "" else super()._deserialize(value, attr, data, **kwargs)


class Tags(fields.Field):
    """Aceita lista de textos ou texto separado por vírgulas e devolve o texto gravado."""

    def _deserialize(self, value, attr, data, **kwargs):
        if isinstance(value, str):
            return value
        if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
            return ",".join(value)
        raise SchemaError("Tags inválidas")


class BaseSchema(Schema):
    class Meta:
        unknown = EXCLUDE


class TaskSchema(BaseSchema):
    title = fields.Str(
        required=True,
        validate=validate.And(
            _nao_vazio("Título é obrigatório"),
            validate.Length(min=TITULO_MIN, error="Título muito curto"),
            validate.Length(max=TITULO_MAX, error="Título muito longo"),
        ),
        error_messages=_erros("Título inválido", ausente="Título é obrigatório"),
    )
    description = fields.Str(
        allow_none=True, load_default="", error_messages=_erros("Descrição inválida")
    )
    status = fields.Str(
        load_default=STATUS_PENDING,
        validate=validate.OneOf(STATUS_VALIDOS, error="Status inválido"),
        error_messages=_erros("Status inválido"),
    )
    _erro_prioridade = f"Prioridade deve ser entre {PRIORIDADE_MIN} e {PRIORIDADE_MAX}"
    priority = fields.Int(
        strict=True,
        load_default=PRIORIDADE_PADRAO,
        validate=validate.Range(min=PRIORIDADE_MIN, max=PRIORIDADE_MAX, error=_erro_prioridade),
        error_messages=_erros(_erro_prioridade),
    )
    user_id = _id("Usuário inválido")
    category_id = _id("Categoria inválida")
    due_date = DataOpcional(
        format="%Y-%m-%d",
        allow_none=True,
        error_messages={"invalid": "Formato de data inválido. Use YYYY-MM-DD"},
    )
    tags = Tags(allow_none=True)


class UserSchema(BaseSchema):
    name = fields.Str(
        required=True,
        validate=_nao_vazio("Nome é obrigatório"),
        error_messages=_erros("Nome inválido", ausente="Nome é obrigatório"),
    )
    email = fields.Str(
        required=True,
        validate=validate.And(
            _nao_vazio("Email é obrigatório"),
            validate.Regexp(REGEX_EMAIL, error="Email inválido"),
        ),
        error_messages=_erros("Email inválido", ausente="Email é obrigatório"),
    )
    password = fields.Str(
        required=True,
        validate=validate.And(
            validate.Length(min=1, error="Senha é obrigatória"),
            validate.Length(
                min=SENHA_MIN, error=f"Senha deve ter no mínimo {SENHA_MIN} caracteres"
            ),
            _cabe_no_bcrypt,
        ),
        error_messages=_erros("Senha inválida", ausente="Senha é obrigatória"),
    )
    role = fields.Str(
        validate=validate.OneOf(ROLES_VALIDOS, error="Role inválido"),
        error_messages=_erros("Role inválido"),
    )
    active = fields.Bool(error_messages=_erros("Campo active inválido"))


class CategorySchema(BaseSchema):
    name = fields.Str(
        required=True,
        validate=_nao_vazio("Nome é obrigatório"),
        error_messages=_erros("Nome inválido", ausente="Nome é obrigatório"),
    )
    description = fields.Str(
        allow_none=True, load_default="", error_messages=_erros("Descrição inválida")
    )
    color = fields.Str(
        load_default=COR_PADRAO,
        validate=validate.Regexp(REGEX_COR, error="Cor inválida. Use #RRGGBB"),
        error_messages=_erros("Cor inválida. Use #RRGGBB"),
    )


class LoginSchema(BaseSchema):
    _erro = "Email e senha são obrigatórios"
    email = fields.Str(
        required=True, validate=validate.Length(min=1, error=_erro), error_messages=_erros(_erro)
    )
    password = fields.Str(
        required=True, validate=validate.Length(min=1, error=_erro), error_messages=_erros(_erro)
    )


class PesquisaSchema(BaseSchema):
    q = fields.Str(attribute="termo")
    status = fields.Str()
    priority = fields.Int(error_messages=_erros("Prioridade inválida"))
    user_id = _id("Usuário inválido")


class PaginacaoSchema(BaseSchema):
    page = fields.Int(
        load_default=1,
        validate=validate.Range(min=1, max=ID_MAX // PAGINA_TAMANHO_MAX, error="Page inválido"),
        error_messages=_erros("Page inválido"),
    )
    _erro_limit = f"Limit deve ser entre 1 e {PAGINA_TAMANHO_MAX}"
    limit = fields.Int(
        load_default=PAGINA_TAMANHO_PADRAO,
        validate=validate.Range(min=1, max=PAGINA_TAMANHO_MAX, error=_erro_limit),
        error_messages=_erros(_erro_limit),
    )


def validar_corpo(schema, dados, parcial=False, aceita_vazio=False):
    if not isinstance(dados, dict) or (not dados and not aceita_vazio):
        raise ValidationError("Dados inválidos")
    return _carregar(schema, dados, parcial)


def validar_pesquisa(argumentos):
    return _carregar(PesquisaSchema(), _sem_vazios(argumentos))


def validar_paginacao(argumentos):
    """Sem page nem limit na requisição, devolve None: a listagem sai completa."""
    informados = _sem_vazios(argumentos)
    if not informados.keys() & {"page", "limit"}:
        return None
    return _carregar(PaginacaoSchema(), informados)


def _sem_vazios(argumentos):
    return {campo: valor for campo, valor in argumentos.items() if valor != ""}


def _carregar(schema, dados, parcial=False):
    try:
        return schema.load(dados, partial=parcial)
    except SchemaError as erro:
        raise ValidationError(_primeira_mensagem(erro.messages)) from erro


def _primeira_mensagem(mensagens):
    while not isinstance(mensagens, str):
        mensagens = next(iter(mensagens.values() if isinstance(mensagens, dict) else mensagens))
    return mensagens
