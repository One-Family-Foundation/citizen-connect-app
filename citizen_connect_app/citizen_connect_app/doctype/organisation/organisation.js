let L2_PARENT = {};
let GEO_L2_PARENT = {};

async function load_l2_map() {
    const rows = await frappe.db.get_list("Category", {
        filters: { category_level: "L2" },
        fields: ["name", "parent_category"],
        limit: 0
    });

    L2_PARENT = Object.fromEntries(
        rows.map(r => [r.name, r.parent_category])
    );
}

async function load_geo_l2_map() {
    const rows = await frappe.db.get_list("Geography L2", {
        fields: ["name", "geo_l1"],
        limit: 0
    });

    GEO_L2_PARENT = Object.fromEntries(
        rows.map(r => [r.name, r.geo_l1])
    );
}

frappe.ui.form.on("Organisation", {
  before_load(frm) {
    if (frm.is_new()) {
        frm.set_value("country", "");
    }
},
  country(frm) {
    frm.clear_table("geo_l1");
    frm.clear_table("geo_l2");
  
    frm.refresh_field("geo_l1");
    frm.refresh_field("geo_l2");
},
    onload: async function (frm) {
        await Promise.all([
            load_l2_map(),
            load_geo_l2_map()
        ]);
    },

    refresh: async function (frm) {
        await Promise.all([
            load_l2_map(),
            load_geo_l2_map()
        ]);
        toggle_donation_link(frm);
        if (!frm.is_new()) {

    frm.add_custom_button(
        __("Share Registration URL"),
        () => {
            const link = get_registration_link(frm);

            frappe.utils.copy_to_clipboard(link);

            frappe.show_alert({
                message: __("Registration URL copied successfully"),
                indicator: "green"
            });
        },
        __("Share Registration")
    );

    frm.add_custom_button(
        __("Share Registration QR"),
        () => {
            const link = get_registration_link(frm);

            const qr_url =
                `https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=${encodeURIComponent(link)}`;

            const dialog = new frappe.ui.Dialog({
                title: __("Registration QR Code"),
                fields: [
                    {
                        fieldtype: "HTML",
                        fieldname: "qr_preview"
                    }
                ]
            });

            dialog.fields_dict.qr_preview.$wrapper.html(`
                <div style="text-align:center;padding:15px;">
                    <img src="${qr_url}"
                         style="width:250px;height:250px;">
                    <br><br>
                  <div style="display:flex; justify-content:center; gap:10px; margin-top:15px;">
    <button class="btn btn-primary" id="share-qr">
        <i class="fa fa-share-alt"></i>
        ${__("Share QR")}
    </button>

    <button class="btn btn-default" id="download-qr">
        <i class="fa fa-download"></i>
        ${__("Download QR")}
    </button>
</div>
                </div>
            `);

            dialog.show();
            dialog.$wrapper.find("#share-qr").on("click", async () => {
    try {
        const response = await fetch(qr_url);
        const blob = await response.blob();

        const file = new File(
            [blob],
            "organisation-registration-qr.png",
            { type: "image/png" }
        );

        if (navigator.canShare && navigator.canShare({ files: [file] })) {
            await navigator.share({
                title: "Organisation Registration",
                text: "Scan this QR code to register with our organisation.",
                files: [file]
            });
        } else if (navigator.share) {
            await navigator.share({
                title: "Organisation Registration",
                text: link
            });
        } else {
            frappe.utils.copy_to_clipboard(link);

            frappe.show_alert({
                message: __("Registration URL copied. You can share it manually."),
                indicator: "green"
            });
        }
    } catch (error) {
        if (error.name !== "AbortError") {
            frappe.msgprint(__("Unable to share QR code."));
        }
    }
});
            dialog.$wrapper.find("#download-qr").on("click", () => {
                const a = document.createElement("a");
                a.href = qr_url;
                a.download = "organisation-registration-qr.png";
                a.click();
            });
        },
        __("Share Registration")
    );
}
        if (frappe.user.has_role("NGO Admin Role Profile")) {
        frm.set_df_property("status", "read_only", 1);
         frm.set_df_property("status", "hidden", 0);
    }
    },
    donation(frm) {
        toggle_donation_link(frm);
    },
    
    donation_link(frm) {
        if (frm.doc.donation_link) {
            validate_donation_link(frm);
        }
    },
    setup(frm) {
        // Category L1
        frm.set_query("category_l1", () => ({
            filters: { category_level: "L1" }
        }));

        // Category L2
        frm.set_query("category_l2", () => {
            const l1 = (frm.doc.category_l1 || [])
                .map(r => r.category)
                .filter(Boolean);

            return {
                filters: {
                    category_level: "L2",
                    parent_category: ["in", l1.length ? l1 : [""]]
                }
            };
        });

        // Geo L1
       

frm.set_query("geo_l1", () => {
  
    return {
        filters: {
            country_name: frm.doc.country
        }
    };
});


        // Geo L2
        frm.set_query("geo_l2", () => {
            const geo_l1 = (frm.doc.geo_l1 || [])
                .map(r => r.geo_l1)
                .filter(Boolean);

            return {
                filters: {
                    geo_l1: ["in", geo_l1.length ? geo_l1 : [""]]
                }
            };
        });

        // NGO Admin
        frm.set_query("user", "ngo_admin", () => ({
            filters: {
                role_profile_name: "NGO Admin Role Profile",
                enabled: 1
            }
        }));
    },

    category_l1(frm) {
        sync_l2(frm);
    },

    geo_l1(frm) {
        sync_geo_l2(frm);
    },

    validate(frm) {
        sync_l2(frm, true);
        sync_geo_l2(frm, true);
        validate_donation_link(frm);
    }
});

frappe.ui.form.on("Category Child Table", {
    category_remove(frm) {
        sync_l2(frm);
    }
});

frappe.ui.form.on("Child Geo L1", {
    geo_l1_remove(frm) {
        sync_geo_l2(frm);
    }
});

function sync_l2(frm, silent = false) {
    const rows = frm.doc.category_l2 || [];

    if (!rows.length) return;

    const l1 = new Set(
        (frm.doc.category_l1 || [])
            .map(r => r.category)
            .filter(Boolean)
    );

    const keep = rows.filter(r => {
        const parent = L2_PARENT[r.category];
        return parent === undefined || l1.has(parent);
    });

    if (keep.length === rows.length) return;

    frm.clear_table("category_l2");

    keep.forEach(r => {
        Object.assign(frm.add_child("category_l2"), {
            category: r.category
        });
    });

    frm.refresh_field("category_l2");

    if (!silent) {
        frappe.show_alert({
            message: __(
                "Removed L2 categories whose parent was deselected"
            ),
            indicator: "orange"
        });
    }
}

function sync_geo_l2(frm, silent = false) {
    const rows = frm.doc.geo_l2 || [];

    if (!rows.length) return;

    const geo_l1 = new Set(
        (frm.doc.geo_l1 || [])
            .map(r => r.geo_l1)
            .filter(Boolean)
    );

    const keep = rows.filter(r => {
        const parent = GEO_L2_PARENT[r.geo_l2];
        return parent === undefined || geo_l1.has(parent);
    });

    if (keep.length === rows.length) return;

    frm.clear_table("geo_l2");

    keep.forEach(r => {
        Object.assign(frm.add_child("geo_l2"), {
            geo_l2: r.geo_l2
        });
    });

    frm.refresh_field("geo_l2");

    if (!silent) {
        frappe.show_alert({
            message: __(
                "Removed Geo L2 locations whose parent was deselected"
            ),
            indicator: "orange"
        });
    }
}
function toggle_donation_link(frm) {
    frm.toggle_display(
        "donation_link",
        !!frm.doc.donation
    );

    frm.toggle_reqd(
        "donation_link",
        !!frm.doc.donation
    );

    if (!frm.doc.donation && frm.doc.donation_link) {
        frm.set_value("donation_link", "");
    }
}

function validate_donation_link(frm) {
    const url = (frm.doc.donation_link || "").trim();

    if (!frm.doc.donation) return;

    if (!url) {
        frappe.throw(__("Please enter the Donation Link."));
    }

    try {
        const parsed = new URL(url);

        if (
            !["http:", "https:"].includes(parsed.protocol) ||
            !parsed.hostname.includes(".")
        ) {
            throw new Error("Invalid URL");
        }
    } catch (e) {
        frappe.throw(
            __("Please enter a valid Donation URL starting with https:// or http://.")
        );
    }
}
function get_registration_link(frm) {
    const frontend_url = window.location.hostname.startsWith("dev.")
        ? "https://dev.citizen-connect.org"
        : "https://citizen-connect.org";

    return `${frontend_url}/en/signup?next=%2Fprofile&organisation_id=${encodeURIComponent(frm.doc.name)}`;
}