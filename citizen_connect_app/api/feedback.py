
import frappe

from samaaja.utils.custom_response import custom_response
from citizen_connect_app.services.feedback_manager import create_feedback
from citizen_connect_app.utils.error_logger import ErrorLogger


@frappe.whitelist(allow_guest=True)
def submit_feedback():
    try:
        data = {
            "rating": frappe.form_dict.get("rating"),
            "improvement_description": frappe.form_dict.get("improvement_description"),
            "other_feedback": frappe.form_dict.get("other_feedback")
        }

        return create_feedback(
            feedback_data=data
        ).to_custom_response()

    except Exception as e:
        ErrorLogger.log(e)
        return custom_response(
            status_code=500,
            message="An error occurred while submitting feedback.",
            data={"error": str(e)},
            error_data={"traceback": frappe.get_traceback()},
        )
