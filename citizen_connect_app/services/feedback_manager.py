
import frappe

from samaaja.utils.result import Result
from citizen_connect_app.utils.error_logger import ErrorLogger
from citizen_connect_app.models.feedback import Feedback


def create_feedback(feedback_data: dict) -> Result:
    try:
        feedback = Feedback(**feedback_data)

        user = frappe.session.user

        doc = frappe.get_doc({
            "doctype": "Feedback",
            "user": None if user == "Guest" else user,
            "rating": feedback.rating,
            "improvement_description": feedback.improvement_description,
            "other_feedback": feedback.other_feedback
        })

        doc.insert(ignore_permissions=True)

        return Result.success(
            message="Feedback submitted successfully.",
            data=doc.as_dict()
        )

    except Exception as e:
        ErrorLogger.log(e)

        return Result.failure(
            message="Failed to submit feedback.",
            data={"error": str(e)},
            error_data={"traceback": frappe.get_traceback()}
        )
