from flask import request
from werkzeug.exceptions import BadRequest, HTTPException

from errors import TipoInesperado


def ler_json():
    """Corpo ilegível mantém o 500 que estas rotas sempre devolveram."""
    try:
        return request.get_json()
    except HTTPException:
        raise TipoInesperado("corpo JSON ilegível") from None


def ler_json_admin():
    """Nas rotas administrativas, JSON malformado responde 400, sem o texto do parser."""
    try:
        return request.get_json()
    except BadRequest as erro:
        if erro.code != BadRequest.code:  # 415: tipo de conteúdo não suportado
            raise
        raise BadRequest() from None
