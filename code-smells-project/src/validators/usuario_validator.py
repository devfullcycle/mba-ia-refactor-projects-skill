from src.errors import DadosInvalidos
from src.validators.comum import exigir_corpo, exigir_objeto, ler_texto


def _ler_campos(dados, campos, mensagem_obrigatorio):
    valores = [dados.get(campo, "") for campo in campos]
    if not all(valores):
        raise DadosInvalidos(mensagem_obrigatorio)
    return {
        campo: ler_texto(valor, f"{campo.capitalize()} deve ser um texto")
        for campo, valor in zip(campos, valores)
    }


def validar_cadastro(dados):
    return _ler_campos(
        exigir_corpo(dados), ("nome", "email", "senha"), "Nome, email e senha são obrigatórios"
    )


def validar_login(dados):
    return _ler_campos(exigir_objeto(dados), ("email", "senha"), "Email e senha são obrigatórios")
