CAMPOS_PRODUTO = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
CAMPOS_USUARIO = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_USUARIO_LOGIN = ("id", "nome", "email", "tipo")


def _selecionar(registro, campos):
    return {campo: registro[campo] for campo in campos}


def serializar_produto(produto):
    return _selecionar(produto, CAMPOS_PRODUTO)


def serializar_usuario(usuario):
    return _selecionar(usuario, CAMPOS_USUARIO)


def serializar_login(usuario):
    return _selecionar(usuario, CAMPOS_USUARIO_LOGIN)
