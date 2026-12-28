frappe.ui.form.on("Post", {
    onload(frm) {
        if (frm.is_new()) {
            frm.set_value("user", frappe.session.user);
        }

        frm.set_query("org", function () {
            return {
                query: "citizen_connect_app.citizen_connect_app.doctype.post.post.get_user_organisations"
            };
        });
    }
});