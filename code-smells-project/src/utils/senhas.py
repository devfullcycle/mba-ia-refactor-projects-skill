"""Hash e verificação de senha com bcrypt."""
import bcrypt

TAMANHO_MAXIMO_BYTES = 72  # limite do algoritmo bcrypt


def cabe_no_bcrypt(senha):
    return len(senha.encode("utf-8")) <= TAMANHO_MAXIMO_BYTES


def gerar_hash(senha):
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha, senha_hash):
    return cabe_no_bcrypt(senha) and bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
