
import frappe
from frappe.model.document import Document
from frappe.utils import escape_html


class Case(Document):

    def validate(self):
        if self.workflow_state == "Resolved" and not (self.case_summary or "").strip():
            frappe.throw("Case Summary is mandatory before completing the case.")

    def on_update(self):
        self.send_donation_email()

    def send_donation_email(self):

        frappe.logger("donation_email").info(
            f"Checking donation email for Case: {self.name}"
        )
        print("DONATION FUNCTION STARTED")
        if self.workflow_state != "Resolved":
            frappe.logger("donation_email").info(
                f"Skipped: Case {self.name} is not Resolved."
            )
            return

        if self.get("custom_donation_email_sent"):
            frappe.logger("donation_email").info(
                f"Skipped: Donation email already sent for Case {self.name}."
            )
            return

        if not self.ngo:
            frappe.logger("donation_email").warning(
                f"Skipped: No Organisation assigned to Case {self.name}."
            )
            return

        if not self.email_id:
            frappe.logger("donation_email").warning(
                f"Skipped: Creator email is missing for Case {self.name}."
            )
            return

        organisation = frappe.get_doc("Organisation", self.ngo)

        if not organisation.custom_donation:
            frappe.logger("donation_email").info(
                f"Skipped: Donation is disabled for Organisation {self.ngo}."
            )
            return

        if not organisation.custom_donation_link:
            frappe.logger("donation_email").warning(
                f"Skipped: Donation link is missing for Organisation {self.ngo}."
            )
            return

        donation_link = escape_html(organisation.custom_donation_link)

        message = f"""
            <p>Hello {escape_html(self.user_name or "User")},</p>

            <p>Your case <b>{escape_html(self.name)}</b> has been resolved.</p>

            <p>The organisation has enabled donations.
            You can support them using the link below:</p>

            <p>
                <a href="{donation_link}" target="_blank">
                    Donate Now
                </a>
            </p>

            <p>Thank you for using Citizen Connect.</p>
        """

        # Email sending temporarily disabled for testing
        # frappe.sendmail(
        #     recipients=[self.email_id],
        #     subject=f"Donation Details for Case {self.name}",
        #     message=message,
        #     reference_doctype="Case",
        #     reference_name=self.name
        # )
        self.db_set("custom_donation_email_sent", 1)
        frappe.logger("donation_email").info(
            f"DONATION EMAIL TEST SUCCESS | "
            f"Case: {self.name} | "
            f"Recipient: {self.email_id} | "
            f"Organisation: {self.ngo} | "
            f"Donation Link: {organisation.custom_donation_link}"
        )
