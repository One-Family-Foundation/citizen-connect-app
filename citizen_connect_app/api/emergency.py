import frappe

from samaaja.utils.custom_response import custom_response
from citizen_connect_app.services.emergency_manager import (
    get_emergencies,
)
from citizen_connect_app.utils.error_logger import ErrorLogger


@frappe.whitelist(allow_guest=True)
def get_list(
    limit=10,
    offset=0,
    country=None,
    search=None
):
    try:
        result = get_emergencies(
            limit=limit,
            offset=offset,
            country=country,
            search=search
        )

        return result.to_custom_response()

    except Exception as e:
        ErrorLogger.log(e)

        return custom_response(
            message="Failed to fetch emergency list.",
            status_code=500,
            error=True,
        )