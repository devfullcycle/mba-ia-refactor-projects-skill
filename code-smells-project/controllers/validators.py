from config.settings import Config
from middlewares.error_handler import ValidationError


def validar_payload_produto(dados):
    """Valida e normaliza payload de criação/atualização de produto com Guard Clauses."""
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")

    for campo in ("nome", "preco", "estoque"):
        if campo not in dados:
            raise ValidationError(f"{campo.capitalize()} é obrigatório")

    nome = str(dados.get("nome", "")).strip()
    descricao = str(dados.get("descricao", "")).strip()
    preco = dados.get("preco")
    estoque = dados.get("estoque")
    categoria = dados.get("categoria", Config.DEFAULT_CATEGORY)

    if isinstance(preco, bool) or not isinstance(preco, (int, float)) or preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if isinstance(estoque, bool) or not isinstance(estoque, int) or estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < Config.PRODUCT_NAME_MIN_LENGTH:
        raise ValidationError("Nome muito curto")
    if len(nome) > Config.PRODUCT_NAME_MAX_LENGTH:
        raise ValidationError("Nome muito longo")
    if categoria not in Config.VALID_CATEGORIES:
        raise ValidationError(f"Categoria inválida. Válidas: {Config.VALID_CATEGORIES}")

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": float(preco),
        "estoque": estoque,
        "categoria": categoria
    }


def validar_payload_usuario(dados):
    """Valida e normaliza payload de criação de usuário (senha obrigatória, sem fallback)."""
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")

    nome = str(dados.get("nome", "")).strip()
    email = str(dados.get("email", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    tipo = dados.get("tipo", Config.DEFAULT_USER_ROLE)

    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if tipo not in Config.VALID_USER_ROLES:
        raise ValidationError(f"Tipo de usuário inválido. Válidos: {Config.VALID_USER_ROLES}")

    return {
        "nome": nome,
        "email": email,
        "senha": senha,
        "tipo": tipo
    }


def validar_payload_pedido(dados):
    """Valida payload de criação de pedido."""
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")

    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens or not isinstance(itens, list) or len(itens) == 0:
        raise ValidationError("Pedido deve ter pelo menos 1 item")

    return usuario_id, itens
