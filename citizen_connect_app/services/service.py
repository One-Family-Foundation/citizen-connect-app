import json
import frappe

from citizen_connect_app.utils.error_logger import ErrorLogger
from samaaja.utils.result import Result
from citizen_connect_app.utils.translations import translate_or_get_from_cache


class ServiceManager:

    CATEGORIES_CACHE_KEY = "service_categories_v1"

    @staticmethod
    def get_list(
        limit=10,
        offset=0,
        category_l1=None,
        category_l2=None,
        country=None,
        geo1=None,
        geo2=None,
        lang="en",
        service_status="Approved",
        availability_status="Active",
    ) -> Result:
        try:
            # Validate pagination parameters
            limit = max(1, min(int(limit), 100))
            offset = max(0, int(offset))

            # Build filters dynamically
            filters = []
            values = []

            # Category filters
            if category_l2:
                # Exact L2 match
                filters.append("s.category_l2 = %s")
                values.append(category_l2)

            elif category_l1:
                # All L2s under the selected L1
                filters.append("s.category_l1 = %s")
                values.append(category_l1)
            if service_status:
                filters.append("s.service_status = %s")
                values.append(service_status)
            if availability_status:
                filters.append("s.availability_status = %s")
                values.append(availability_status)

            # Location levels in priority order: (condition, value)
            levels = []

            if geo2:
                geo2_id = frappe.db.get_value("Geography L2", {"geo_l2": geo2}, "name")
                levels.append(("""
                    EXISTS (
                        SELECT 1 FROM `tabChild Geo L2` cgl2
                        WHERE cgl2.parent = s.name
                          AND cgl2.parenttype = 'Service'
                          AND cgl2.parentfield = 'service_geo2'
                          AND cgl2.geo_l2 = %s
                    )
                """, geo2_id or geo2))

            if geo1:
                geo1_id = frappe.db.get_value("Geography L1", {"geo_l1": geo1}, "name")
                levels.append(("""
                    EXISTS (
                        SELECT 1 FROM `tabChild Geo L1` cgl1
                        WHERE cgl1.parent = s.name
                          AND cgl1.parenttype = 'Service'
                          AND cgl1.parentfield = 'service_geo1'
                          AND cgl1.geo_l1 = %s
                    )
                """, geo1_id or geo1))

            if country:
                # Country applies to every level
                filters.append("s.service_country = %s")
                values.append(country)
                levels.append(("1 = 1", None))

            # Use the first level that has at least one match
            for condition, value in levels:
                level_filters = filters + [condition]
                level_values = values + ([value] if value is not None else [])

                if frappe.db.sql(
                    f"SELECT 1 FROM `tabService` s WHERE {' AND '.join(level_filters)} LIMIT 1",
                    level_values,
                ):
                    filters, values = level_filters, level_values
                    break
            else:
                # Location was sent but nothing matched
                if levels:
                    return Result.success(
                        message="Services fetched successfully.",
                        data={
                            "services": [],
                            "limit": limit,
                            "offset": offset,
                            "has_more": False,
                        },
                    )
            where_clause = ""
            if filters:
                where_clause = "WHERE " + " AND ".join(filters)

            values.extend([limit, offset])

            services = frappe.db.sql(
                    f"""
                    SELECT
                        s.name AS id,
                        s.title,
                        s.description,
                        s.service_country,
                        (
                           SELECT JSON_ARRAYAGG(cgl1.geo_l1)
                           FROM `tabChild Geo L1` cgl1
                           WHERE cgl1.parent = s.name
                           AND cgl1.parenttype = 'Service'
                           AND cgl1.parentfield = 'service_geo1'
                        ) AS service_geo1,
                        (
                           SELECT JSON_ARRAYAGG(cgl2.geo_l2)
                           FROM `tabChild Geo L2` cgl2
                           WHERE cgl2.parent = s.name
                           AND cgl2.parenttype = 'Service'
                           AND cgl2.parentfield = 'service_geo2'
                        ) AS service_geo2,
                        s.cost_model,
                        s.cost_details,
                        s.availability_status,
                        s.is_financial_support,
                        s.service_channel,
                        s.service_status,
                        s.creation,
                        s.modified,
                        s.eligibility_condition,
                        s.contact_number,
                        s.email,
                        s.whatsapp_number,
                        s.rating,
                        s.category_l1 AS l1_name,
                        s.category_l2 AS l2_name,
                        org.org_name AS ngo_name
                        

                    FROM `tabService` s

                    LEFT JOIN `tabOrganisation` org
                        ON org.name = s.ngo_org
                    

                    {where_clause}

                    ORDER BY s.modified DESC
                    LIMIT %s OFFSET %s
                    """,
                    values,
                    as_dict=True,
                )
            
            # Transform raw rows into domain objects
            service_list = []
            for row in services:
                service = ServiceManager._to_service(row,lang)
                service_list.append(service)

            return Result.success(
                message="Services fetched successfully.",
                data={
                    "services": service_list,
                    "limit": limit,
                    "offset": offset,
                    "has_more": len(service_list) == limit,
                },
            )

        except Exception as e:
            ErrorLogger.log(e)
            raise

    @staticmethod
    def get(service_id: str,lang="en") -> Result:
        try:
            service = frappe.db.sql(
                """
                SELECT
                    s.name AS id,
                    s.title,
                    s.description,
                    s.service_country,
                    (
                           SELECT JSON_ARRAYAGG(cgl1.geo_l1)
                           FROM `tabChild Geo L1` cgl1
                           WHERE cgl1.parent = s.name
                           AND cgl1.parenttype = 'Service'
                           AND cgl1.parentfield = 'service_geo1'
                        ) AS service_geo1,
                        (
                           SELECT JSON_ARRAYAGG(cgl2.geo_l2)
                           FROM `tabChild Geo L2` cgl2
                           WHERE cgl2.parent = s.name
                           AND cgl2.parenttype = 'Service'
                           AND cgl2.parentfield = 'service_geo2'
                        ) AS service_geo2,
                    s.cost_model,
                    s.cost_details,
                    s.availability_status,
                    s.is_financial_support,
                    s.service_channel,
                    s.service_status,
                    s.creation,
                    s.modified,
                    s.contact_number,
                    s.email,
                    s.whatsapp_number,
                    s.eligibility_condition,
                    s.rating,
                    s.category_l1 AS l1_name,
                    s.category_l2 AS l2_name,
                    org.org_name AS ngo_name

                    

                FROM `tabService` s

                LEFT JOIN `tabOrganisation` org
                    ON org.name = s.ngo_org    

                

                WHERE s.name = %s
                """,
                (service_id,),
                as_dict=True,
            )

            if not service:
                return Result.not_found(message="Service not found.")

            row = service[0]
            service_data = ServiceManager._to_service(row,lang)

            return Result.success(
                message="Service fetched successfully.",
                data=service_data,
            )
        except Exception as e:
            ErrorLogger.log(e)
            raise
    @staticmethod
    def _to_service(row, lang=None) -> dict:
        geo1_values = row.get("service_geo1") or []
        geo2_values = row.get("service_geo2") or []

        if isinstance(geo1_values, str):
            geo1_values = json.loads(geo1_values)
        geo1_list = []
        for name in geo1_values:
            label = frappe.db.get_value("Geography L1", name, "geo_l1")
            geo1_list.append({
            "name": name,
            "display_name": label or name,
        })    
        if isinstance(geo2_values, str):
            geo2_values = json.loads(geo2_values)
        geo2_list = []
        for name in geo2_values:
            label = frappe.db.get_value("Geography L2", name, "geo_l2")
            geo2_list.append({
            "name": name,
            "display_name": label or name,
        })    
        return {
            "id": row["id"],
            "title": translate_or_get_from_cache(row["title"], lang),
            "description": translate_or_get_from_cache(row["description"], lang),
            "location": {
                "country": {
                    "name": row["service_country"],
                    "display_name": frappe._(row["service_country"], lang=lang),
                },
                "geo1": geo1_list,
                "geo2": geo2_list,
            },
            "cost_model": translate_or_get_from_cache(row["cost_model"], lang),
            "cost_details": translate_or_get_from_cache(row["cost_details"], lang),
            "availability_status": translate_or_get_from_cache(row["availability_status"], lang),
            "is_financial_support": row["is_financial_support"],
            "service_channel": translate_or_get_from_cache(row["service_channel"], lang),
            "service_status": translate_or_get_from_cache(row["service_status"], lang),
            "creation": row["creation"],
            "modified": row["modified"],
            "eligibility_condition": translate_or_get_from_cache(row["eligibility_condition"], lang),
            "rating": row["rating"],
            "ngo_name": translate_or_get_from_cache(row["ngo_name"], lang),
            "mobile_number": row["contact_number"],
            "email_id": row["email"],
            "whatsapp_mobile_number": row["whatsapp_number"],
            "service_category": {
                "l1": {"name":row["l1_name"],"display_name": frappe._(row["l1_name"], lang=lang)},
                "l2": {"name": row["l2_name"],"display_name": frappe._(row["l2_name"], lang=lang)},
            },
        }

    @staticmethod
    def get_categories(lang:str) -> Result:
        cache = frappe.cache()

        try:
            cached_data = cache.get_value(ServiceManager.CATEGORIES_CACHE_KEY)
            if cached_data:
                frappe.logger().info("Locations API: Cache Hit")
                return Result.success(
                    message="Services fetched successfully.",
                    data=cached_data,
                )

            rows = frappe.db.sql(
                """
                SELECT
                    l1.name AS l1_id,
                    l1.catalogue_name AS l1_name,
                    l2.name AS l2_id,
                    l2.catalogue_name AS l2_name
                FROM `tabCategory` l1
                LEFT JOIN `tabCategory` l2
                    ON l2.parent_category = l1.name
                    AND l2.category_level = 'L2'
                WHERE l1.category_level = 'L1'
                ORDER BY l1.catalogue_name, l2.catalogue_name;
                """,
                as_dict=True,
            )

            categories = {}
            for row in rows:
                l1_id = row["l1_id"]
                if l1_id not in categories:
                    categories[l1_id] = {
                        "id": l1_id,
                        "name": row["l1_name"],
                        "display_name": frappe._(row["l1_name"], lang=lang),
                        "children": [],
                    }

                if row["l2_id"]:
                    categories[l1_id]["children"].append(
                        {"id": row["l2_id"], "name": row["l2_name"], "display_name": frappe._(row["l2_name"], lang=lang)}
                    )

            response = {"categories": list(categories.values())}
            cache.set_value(
                ServiceManager.CATEGORIES_CACHE_KEY+lang,
                response,
                expires_in_sec=3600,
            )
            return Result.success(
                message="Services Fetched successfully", data=response
            )

        except Exception as e:
            ErrorLogger.log(e)
            raise

def clear_categories_cache(doc=None, method=None):
    frappe.cache().delete_value(ServiceManager.CATEGORIES_CACHE_KEY)