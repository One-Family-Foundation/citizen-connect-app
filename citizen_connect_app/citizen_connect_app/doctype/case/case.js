frappe.ui.form.on("Case", {
    refresh(frm) {
        toggle_case_summary(frm);
        set_ngo_admin_filter(frm);
    },

    ngo(frm) {
        frm.set_value("ngo_admin", "");
        set_ngo_admin_filter(frm);
    },

    workflow_state(frm) {
        toggle_case_summary(frm);
    },

    before_workflow_action(frm) {
        if (frm.selected_workflow_action === "Complete" && !(frm.doc.case_summary || "").trim()) {
            frappe.throw(__("Please enter the Case Summary before completing the case."));
        }
    },
});

function set_ngo_admin_filter(frm) {
    // Register the filter for the Organisation Admin field
    frm.set_query("ngo_admin", function () {
        return {
            filters: {
                name: ["in", frm._ngo_admin_users || [""]]
            }
        };
    });

    // No Organisation selected: show no admins
    if (!frm.doc.ngo) {
        frm._ngo_admin_users = [];
        return;
    }

    // Fetch admins from the selected Organisation
    frappe.db.get_doc("Organisation", frm.doc.ngo)
        .then(doc => {
            // Ignore stale results if the Organisation changed
            if (frm.doc.ngo !== doc.name) {
                return;
            }

            frm._ngo_admin_users = (doc.ngo_admin || [])
                .map(row => row.user)
                .filter(Boolean);

            frm.refresh_field("ngo_admin");
        });
}


function toggle_case_summary(frm) {
    const state = frm.doc.workflow_state;
    const show = ["In progress", "Resolved", "Closed"].includes(state);

    frm.toggle_display("case_summary", show);
    frm.set_df_property("case_summary", "read_only", state === "In progress" ? 0 : 1);
}
