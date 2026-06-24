"""Interview status state machine.

Direct port of INTERVIEW_TRANSITIONS from the Salam Portal recruitment module.
Maps  current_status -> role -> [allowed next statuses].  The generic
`set_interview_status` endpoint enforces this so neither a HOD nor HR can make a
move that isn't theirs to make (e.g. a HOD jumping to Hired, or HR setting a
HOD-only outcome).

Roles here are the Salam recruitment roles, resolved from the current user:
  - "hr"  -> user has the "HR Manager" role
  - "hod" -> user has the "Recruitment HOD" role
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

# current_status (None/"" means no interview_status yet) -> role -> allowed next
INTERVIEW_TRANSITIONS = {
    "Awaiting HR Confirmation": {
        "hr": ["Scheduled"],
    },
    "Scheduled": {
        "hod": ["No Show", "Awaiting Offer", "Rejected"],
    },
    "No Show": {
        # HR closes it out, or uses the dedicated reschedule route (handled
        # separately because it also wipes proposed/confirmed dates).
        "hr": ["Not Interested"],
    },
    "Awaiting Offer": {
        "hr": ["Offer Made"],
    },
    "Offer Made": {
        "hr": ["Hired", "Declined"],
    },
}


def role_of(user=None):
    """Resolve the Salam recruitment role of a user: 'hr', 'hod', or ''."""
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if "HR Manager" in roles or "System Manager" in roles:
        return "hr"
    if "Recruitment HOD" in roles:
        return "hod"
    return ""


def allowed_next(current_status, role):
    return INTERVIEW_TRANSITIONS.get(current_status or "", {}).get(role, [])


@frappe.whitelist()
def set_interview_status(applicant_name, new_status):
    """Generic forward status transition, role-checked against the table above.
    Mirrors the /candidate/<id>/interview-status route."""
    applicant = frappe.get_doc("Job Applicant", applicant_name)
    role = role_of()
    if not role:
        frappe.throw(_("You do not have recruitment access."))

    current = applicant.get("interview_status") or ""
    if new_status not in allowed_next(current, role):
        frappe.throw(
            _("Transition '{0}' -> '{1}' is not allowed for role '{2}'.").format(
                current or "(none)", new_status, role
            )
        )

    # Hired requires a reporting date to already be set.
    if new_status == "Hired" and not applicant.get("reporting_date"):
        frappe.throw(_("Set the reporting/start date before marking Hired."))

    applicant.db_set("interview_status", new_status)
    applicant.db_set("interview_status_at", now_datetime())
    frappe.db.commit()

    _post_transition_notify(applicant, new_status, role)
    return {"interview_status": new_status}


def _post_transition_notify(applicant, new_status, role):
    """Fire the notifications that the old module fired on these transitions."""
    # Imported lazily to avoid a circular import at module load.
    from salam_recruitment.api.notifications import notify_role, notify_department_hods

    dept = _department_of(applicant)
    if new_status == "Hired":
        notify_role("HR Manager", f"Candidate hired: {applicant.applicant_name}", applicant.name)
        notify_department_hods(dept, f"Candidate hired: {applicant.applicant_name}", applicant.name)


def _department_of(applicant):
    """Department comes from the linked Job Opening."""
    if applicant.get("department"):
        return applicant.department
    if applicant.get("job_title"):
        return frappe.db.get_value("Job Opening", applicant.job_title, "department")
    return None
