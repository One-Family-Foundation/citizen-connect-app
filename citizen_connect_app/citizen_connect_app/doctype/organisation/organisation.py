import frappe
from frappe.model.document import Document


class Organisation(Document):

    def validate(self):

        if self.is_new():
            if not self.custom_status:
                self.custom_status = "Pending"
            return

        user = frappe.get_doc("User", frappe.session.user)

        if user.role_profile_name == "NGO Admin Role Profile":
            self.custom_status = "Pending"