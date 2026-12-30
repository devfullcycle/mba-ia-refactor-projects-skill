from flask import jsonify

from utils.errors import NotFoundError


class ReportController:
    def __init__(self, user_model, report_service):
        self.user_model = user_model
        self.report_service = report_service

    def summary(self):
        return jsonify(self.report_service.summary()), 200

    def user_report(self, user_id):
        user = self.user_model.find_by_id(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        return jsonify(self.report_service.user_report(user)), 200
