"""Hash de senha com salt."""
import re

from werkzeug.security import check_password_hash, generate_password_hash

FORMATO_HASH = re.compile(r"scrypt:\d+:\d+:\d+\$[^$]+\$[0-9a-f]{128}")


def gerar_hash(senha):
    return generate_password_hash(senha, method="scrypt")


def esta_com_hash(valor):
    return FORMATO_HASH.fullmatch(valor) is not None


def conferir(senha, armazenada):
    return bool(armazenada) and esta_com_hash(armazenada) and check_password_hash(armazenada, senha)
