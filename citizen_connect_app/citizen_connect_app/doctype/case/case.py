import frappe
from frappe.model.document import Document


class Case(Document):
    def validate(self):
        if self.workflow_state == "Completed" and not self.case_summary:
            frappe.throw(
                "Case Summary is mandatory before completing the case."
            )