
import frappe
from frappe.model.document import Document
from frappe.utils import escape_html


class Case(Document):

    def validate(self):
        if self.workflow_state == "Resolved" and not (self.case_summary or "").strip():
            frappe.throw("Case Summary is mandatory before completing the case.")
    
