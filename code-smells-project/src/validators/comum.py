import math

from src.errors import DadosInvalidos

INTEIRO_MAXIMO = 2**63 - 1  # Maior inteiro que o SQLite armazena.


def exigir_objeto(dados):
    if not isinstance(dados, dict):
        raise DadosInvalidos("Dados inválidos")
    return dados


def exigir_corpo(dados):
    if not dados:
        raise DadosInvalidos("Dados inválidos")
    return exigir_objeto(dados)


def ler_texto(valor, mensagem):
    if not isinstance(valor, str):
        raise DadosInvalidos(mensagem)
    return valor


def ler_inteiro(valor, mensagem):
    if isinstance(valor, bool) or not isinstance(valor, int) or abs(valor) > INTEIRO_MAXIMO:
        raise DadosInvalidos(mensagem)
    return valor


def ler_numero(valor, mensagem):
    """Aceita número ou texto numérico finito."""
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        raise DadosInvalidos(mensagem) from None
    if not math.isfinite(numero):
        raise DadosInvalidos(mensagem)
    return numero


def ler_id(valor, mensagem):
    """Aceita inteiro ou texto com dígitos, como a API sempre aceitou."""
    if isinstance(valor, str) and valor.isascii() and valor.isdigit() and len(valor) < 20:
        valor = int(valor)
    return ler_inteiro(valor, mensagem)
