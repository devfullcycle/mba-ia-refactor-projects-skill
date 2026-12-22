from flask import request

from utils.validators import require


def get_required_json():
    return require(request.get_json(), 'Dados inválidos')
