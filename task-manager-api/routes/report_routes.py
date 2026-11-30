from flask import Blueprint, jsonify
from controllers.report_controller import ReportController

report_bp = Blueprint('reports', __name__)


@report_bp.route('/reports/summary', methods=['GET'])
def summary_report():
    response, status_code = ReportController.get_summary_report()
    return jsonify(response), status_code


@report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
def user_report(user_id):
    response, status_code = ReportController.get_user_report(user_id)
    return jsonify(response), status_code
