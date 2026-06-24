"""Interview helpers.

The interview date-negotiation flow now lives in candidate_actions.py
(propose_interview_dates / confirm_interview_date / reschedule_interview) using
the three-field status model, not a native Interview/Interview Feedback record.

This module is kept as a thin place to add optional native-Interview mirroring
later (e.g. also creating an `Interview` doc so it shows on Frappe's built-in
interview calendar). Left intentionally minimal for Phase 1.
"""

import frappe


@frappe.whitelist()
def mirror_to_native_interview(applicant_name):
    """OPTIONAL: create a native Interview record from the confirmed date so the
    Frappe HR interview calendar is populated. Not wired up by default."""
    a = frappe.get_doc("Job Applicant", applicant_name)
    if not a.get("interview_confirmed_date"):
        frappe.throw("No confirmed interview date to mirror.")
    interview = frappe.new_doc("Interview")
    interview.job_applicant = applicant_name
    interview.scheduled_on = a.interview_confirmed_date
    default_round = frappe.db.get_value("Interview Round", {}, "name")
    if default_round:
        interview.interview_round = default_round
    interview.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"interview": interview.name}
