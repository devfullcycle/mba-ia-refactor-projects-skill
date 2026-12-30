from flask import jsonify, request

from validators.user_validator import validate_credentials


class AuthController:
    def __init__(self, auth_service):
        self.auth_service = auth_service

    def login(self):
        email, password = validate_credentials(request.get_json())
        user, token = self.auth_service.login(email, password)
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': token,
        }), 200
