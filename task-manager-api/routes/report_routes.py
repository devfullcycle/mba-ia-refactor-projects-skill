from flask import Blueprint, jsonify

from controllers import report_controller

report_bp = Blueprint('reports', __name__)


@report_bp.route('/reports/summary', methods=['GET'])
def get_summary():
    return jsonify(report_controller.get_summary()), 200


@report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
def get_user_report(user_id):
    return jsonify(report_controller.get_user_report(user_id)), 200
