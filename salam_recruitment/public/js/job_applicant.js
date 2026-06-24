// Custom buttons on the Job Applicant form.
frappe.ui.form.on("Job Applicant", {
    refresh(frm) {
        if (frm.is_new()) return;

        // --- Run AI Screening -------------------------------------------
        frm.add_custom_button(__("Run AI Screening"), () => {
            frappe.call({
                method: "salam_recruitment.api.screening.run_ai_screening",
                args: { applicant_name: frm.doc.name },
                freeze: true,
                freeze_message: __("Queuing AI screening..."),
                callback: () => {
                    frappe.show_alert({
                        message: __("Screening queued — results will appear shortly."),
                        indicator: "blue",
                    });
                },
            });
        }, __("AI"));

        // --- Cross-role redirect ----------------------------------------
        frm.add_custom_button(__("Redirect to Another Role"), () => {
            const d = new frappe.ui.Dialog({
                title: __("Redirect Candidate"),
                fields: [
                    {
                        fieldname: "target",
                        label: __("Target Job Opening"),
                        fieldtype: "Link",
                        options: "Job Opening",
                        reqd: 1,
                    },
                    {
                        fieldname: "copy_screening",
                        label: __("Copy AI screening results"),
                        fieldtype: "Check",
                        default: 1,
                    },
                ],
                primary_action_label: __("Redirect"),
                primary_action(values) {
                    frappe.call({
                        method: "salam_recruitment.api.redirect.redirect_to_role",
                        args: {
                            applicant_name: frm.doc.name,
                            target_job_opening: values.target,
                            copy_screening: values.copy_screening ? 1 : 0,
                        },
                        freeze: true,
                        callback: (r) => {
                            d.hide();
                            if (r.message && r.message.new_applicant) {
                                frappe.set_route("Form", "Job Applicant", r.message.new_applicant);
                            }
                        },
                    });
                },
            });
            d.show();
        }, __("AI"));

        // --- Confirm a proposed interview slot --------------------------
        const slots = (frm.doc.proposed_slots || []).filter((s) => !s.is_confirmed);
        if (slots.length && frm.doc.interview_status === "Awaiting HR Confirmation") {
            frm.add_custom_button(__("Confirm Interview Slot"), () => {
                const d = new frappe.ui.Dialog({
                    title: __("Confirm Slot"),
                    fields: [
                        {
                            fieldname: "row_idx",
                            label: __("Slot"),
                            fieldtype: "Select",
                            options: slots
                                .map((s) => `${s.idx}: ${s.slot_date} ${s.slot_time || ""}`)
                                .join("\n"),
                            reqd: 1,
                        },
                    ],
                    primary_action_label: __("Confirm"),
                    primary_action(values) {
                        const idx = (values.row_idx || "").split(":")[0];
                        frappe.call({
                            method: "salam_recruitment.api.candidate_actions.confirm_interview_date",
                            args: { applicant_name: frm.doc.name, row_idx: idx },
                            freeze: true,
                            callback: () => {
                                d.hide();
                                frm.reload_doc();
                            },
                        });
                    },
                });
                d.show();
            }, __("Interview"));
        }
    },
});

// Toast when a background screening job finishes for the open applicant.
frappe.realtime.on("salam_screening_done", (data) => {
    const frm = cur_frm;
    if (frm && frm.doc && frm.doc.name === data.applicant) {
        frappe.show_alert({ message: data.message, indicator: data.indicator || "green" });
        frm.reload_doc();
    }
});
