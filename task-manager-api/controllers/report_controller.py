from controllers.user_controller import find_user
from models import Task
from services import report_service
from utils.helpers import utc_now


def get_summary():
    return report_service.build_summary(utc_now())


def get_user_report(user_id):
    user = find_user(user_id)
    return report_service.build_user_report(user, Task.list_by_user(user_id), utc_now())
