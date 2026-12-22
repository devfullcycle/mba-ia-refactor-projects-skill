from datetime import datetime

from flask import Blueprint, jsonify

system_bp = Blueprint('system', __name__)


@system_bp.route('/', methods=['GET'])
def index():
    return jsonify({'message': 'Task Manager API', 'version': '1.0'}), 200


@system_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'timestamp': str(datetime.now())}), 200
