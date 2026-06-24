"""Interview date-negotiation glue.

The HOD proposes one or more slots in the `proposed_slots` child table. HR picks
one and calls confirm_slot, which creates the real native Interview record and
links it back. Interview Feedback submission writes the outcome back onto the
Job Applicant so the Workflow remains the single source of truth.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime


@frappe.whitelist()
def confirm_slot(applicant_name, row_idx):
    """Confirm one proposed slot (1-based idx) and create the Interview."""
    applicant = frappe.get_doc("Job Applicant", applicant_name)

    rows = applicant.get("proposed_slots") or []
    match = next((r for r in rows if str(r.idx) == str(row_idx)), None)
    if not match:
        frappe.throw(_("Proposed slot #{0} not found").format(row_idx))

    if applicant.get("confirmed_interview"):
        frappe.throw(_("An interview is already confirmed for this applicant."))

    interview = frappe.new_doc("Interview")
    interview.job_applicant = applicant_name
    interview.designation = applicant.get("designation") or applicant.get("job_title")
    interview.scheduled_on = match.slot_date
    interview.from_time = match.slot_time
    # `interview_round` is mandatory on Interview; pick a sensible default if set.
    default_round = frappe.db.get_value("Interview Round", {}, "name")
    if default_round:
        interview.interview_round = default_round
    interview.insert(ignore_permissions=True)

    # mark the row + cross-link, and advance the workflow state
    for r in rows:
        r.db_set("is_confirmed", 1 if r.idx == match.idx else 0)
    applicant.db_set("confirmed_interview", interview.name)
    applicant.db_set("workflow_state", "Interview Confirmed")
    frappe.db.commit()

    return {"interview": interview.name, "scheduled_on": str(get_datetime(match.slot_date))}


def on_interview_feedback_submit(doc, method=None):
    """doc_event hook: when Interview Feedback is submitted, reflect the outcome
    on the Job Applicant workflow so there is one source of truth."""
    interview = frappe.db.get_value(
        "Interview", doc.interview, ["job_applicant"], as_dict=True
    )
    if not interview or not interview.job_applicant:
        return

    applicant = frappe.get_doc("Job Applicant", interview.job_applicant)
    # Map the feedback result onto the workflow. Interview Feedback has a
    # `result` field (Cleared / Rejected / etc.) depending on version.
    result = (doc.get("result") or "").lower()
    if "clear" in result or "pass" in result:
        applicant.db_set("workflow_state", "Interview Done")
    elif "reject" in result or "fail" in result:
        applicant.db_set("workflow_state", "Rejected")
    frappe.db.commit()
