import frappe
from frappe.model.document import Document


class Post(Document):
    pass



@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def get_user_organisations(doctype, txt, searchfield, start, page_len, filters):
    user = frappe.session.user

    return frappe.db.sql("""
        SELECT DISTINCT org.name, org.org_name
        FROM `tabOrganisation` org
        INNER JOIN `tabUser Child Table` admin
            ON admin.parent = org.name
        WHERE admin.parenttype = 'Organisation'
            AND admin.parentfield = 'ngo_admin'
            AND admin.user = %s
            AND admin.is_active = 1
            AND (
                org.name LIKE %s
                OR org.org_name LIKE %s
            )
        ORDER BY org.org_name
        LIMIT %s, %s
    """, (user, f"%{txt}%", f"%{txt}%", start, page_len))
