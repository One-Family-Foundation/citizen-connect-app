import frappe

from citizen_connect_app.models.emergency import Emergency
from citizen_connect_app.utils.error_logger import ErrorLogger
from samaaja.utils.result import Result
from citizen_connect_app.utils.commons import create_media_url

MIN_LIMIT = 1
MAX_LIMIT = 100
DEFAULT_LIMIT = 10
DEFAULT_OFFSET = 0


def get_emergencies(
    limit=DEFAULT_LIMIT,
    offset=DEFAULT_OFFSET,
    country=None,
    search=None
) -> Result:
    try:
        limit = max(MIN_LIMIT, min(int(limit), MAX_LIMIT))
        offset = max(0, int(offset))

        conditions = []
        values = []

        # Country filter
        if country:
            conditions.append("country = %s")
            values.append(country)

        # Search by title
        if search:
            conditions.append("title LIKE %s")
            values.append(f"%{search}%")

        where_clause = ""

        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT
                country,
                icon,
                title,
                description,
                number
            FROM `tabEmergency`
            {where_clause}
            ORDER BY creation DESC
            LIMIT %s OFFSET %s
        """

        values.extend([limit, offset])

        emergency_rows = frappe.db.sql(
            query,
            tuple(values),
            as_dict=True
        )

        emergencies = [
            Emergency( 
                **{
                    **emergency,
                    "icon": create_media_url(emergency.get("icon"))
                    if emergency.get("icon") else None
                }).model_dump()
            for emergency in emergency_rows
        ]

        return Result.success(
            message="Emergencies fetched successfully.",
            data=emergencies
        )

    except Exception as e:
        ErrorLogger.log(e)

        return Result.failure(
            message="Failed to get emergencies.",
            data={"error": str(e)},
            error_data={
                "traceback": frappe.get_traceback(),
                "filters": {
                    "country": country,
                    "search": search,
                    "limit": limit,
                    "offset": offset
                }
            }
        )