"""HR and HOD actions on a Job Applicant.

Direct port of the candidate routes from recruitment.py. Each method is role
guarded the same way the Flask decorators (@hr_required / @hod_required) gated
the original routes. Department visibility for HODs is enforced natively by
User Permission, so these methods only add the role + state guards.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from salam_recruitment.transitions import role_of
from salam_recruitment.api import notifications


# --------------------------------------------------------------------------
# guards
# --------------------------------------------------------------------------
def _require(role_needed):
    r = role_of()
    if role_needed == "hr" and r != "hr":
        frappe.throw(_("HR access required."), frappe.PermissionError)
    if role_needed == "hod" and r != "hod":
        frappe.throw(_("HOD access required."), frappe.PermissionError)
    if not r:
        frappe.throw(_("Recruitment access required."), frappe.PermissionError)
    return r


def _doc(applicant_name):
    return frappe.get_doc("Job Applicant", applicant_name)


def _department_of(applicant):
    if applicant.get("department"):
        return applicant.department
    if applicant.get("job_title"):
        return frappe.db.get_value("Job Opening", applicant.job_title, "department")
    return None


# --------------------------------------------------------------------------
# HR: push / override / unpush
# --------------------------------------------------------------------------
@frappe.whitelist()
def push(applicant_name):
    """HR pushes a candidate to the HOD."""
    _require("hr")
    a = _doc(applicant_name)
    a.db_set("hr_decision", "pushed")
    a.db_set("hr_pushed_at", now_datetime())
    a.db_set("sla_days_pending", 0)
    frappe.db.commit()
    notifications.notify_department_hods(
        _department_of(a), f"New candidate to review: {a.applicant_name}", a.name
    )
    return {"hr_decision": "pushed"}


@frappe.whitelist()
def override_push(applicant_name, reason):
    """HR pushes despite disagreeing with the AI grade; reason is required."""
    _require("hr")
    if not (reason or "").strip():
        frappe.throw(_("An override reason is required."))
    a = _doc(applicant_name)
    a.db_set("hr_override", 1)
    a.db_set("hr_override_reason", reason.strip())
    a.db_set("hr_decision", "pushed")
    a.db_set("hr_pushed_at", now_datetime())
    a.db_set("sla_days_pending", 0)
    frappe.db.commit()
    notifications.notify_department_hods(
        _department_of(a), f"New candidate to review (HR override): {a.applicant_name}", a.name
    )
    return {"hr_decision": "pushed", "hr_override": 1}


@frappe.whitelist()
def push_bulk(applicant_names):
    """Bulk push. `applicant_names` is a JSON list or comma string."""
    _require("hr")
    import json

    if isinstance(applicant_names, str):
        applicant_names = json.loads(applicant_names) if applicant_names.strip().startswith("[") else applicant_names.split(",")
    pushed = []
    for name in [n.strip() for n in applicant_names if n]:
        push(name)
        pushed.append(name)
    return {"pushed": pushed}


@frappe.whitelist()
def unpush(applicant_name):
    """Undo a push -- only allowed before the HOD has decided."""
    _require("hr")
    a = _doc(applicant_name)
    if a.get("hod_decision"):
        frappe.throw(_("Cannot unpush: the HOD has already decided."))
    a.db_set("hr_decision", "")
    a.db_set("hr_pushed_at", None)
    a.db_set("sla_days_pending", 0)
    frappe.db.commit()
    return {"hr_decision": ""}


# --------------------------------------------------------------------------
# HR: archive / restore / rename / cv-link / notes
# --------------------------------------------------------------------------
@frappe.whitelist()
def remove(applicant_name):
    _require("hr")
    _doc(applicant_name).db_set("archived", 1)
    frappe.db.commit()
    return {"archived": 1}


@frappe.whitelist()
def restore(applicant_name):
    _require("hr")
    _doc(applicant_name).db_set("archived", 0)
    frappe.db.commit()
    return {"archived": 0}


@frappe.whitelist()
def rename_candidate(applicant_name, new_name):
    _require("hr")
    if not (new_name or "").strip():
        frappe.throw(_("Name cannot be empty."))
    _doc(applicant_name).db_set("applicant_name", new_name.strip())
    frappe.db.commit()
    return {"applicant_name": new_name.strip()}


@frappe.whitelist()
def set_cv_link(applicant_name, link):
    _require("hr")  # doc says any role; tighten to hr to match "save external link" usage
    _doc(applicant_name).db_set("cv_link", (link or "").strip())
    frappe.db.commit()
    return {"cv_link": (link or "").strip()}


@frappe.whitelist()
def add_notes(applicant_name, notes):
    """Append to hr_notes/hod_notes depending on role."""
    role = _require_any()
    a = _doc(applicant_name)
    field = "hr_notes" if role == "hr" else "hod_notes"
    existing = a.get(field) or ""
    stamp = now_datetime().strftime("%Y-%m-%d %H:%M")
    a.db_set(field, (existing + f"\n[{stamp}] {notes}").strip())
    frappe.db.commit()
    return {field: a.get(field)}


def _require_any():
    r = role_of()
    if not r:
        frappe.throw(_("Recruitment access required."), frappe.PermissionError)
    return r


# --------------------------------------------------------------------------
# HOD: decide (Call / Hold / Reject)
# --------------------------------------------------------------------------
@frappe.whitelist()
def decide(applicant_name, decision, notes=None):
    """HOD records Call for Interview / Hold / Reject."""
    _require("hod")
    if decision not in ("Call for Interview", "Hold", "Reject"):
        frappe.throw(_("Invalid HOD decision: {0}").format(decision))
    a = _doc(applicant_name)
    if a.get("hr_decision") != "pushed":
        frappe.throw(_("Candidate has not been pushed to the HOD yet."))
    a.db_set("hod_decision", decision)
    a.db_set("hod_notes", (notes or "").strip())
    a.db_set("hod_decided_at", now_datetime())
    frappe.db.commit()
    return {"hod_decision": decision}


# --------------------------------------------------------------------------
# Interview date negotiation
# --------------------------------------------------------------------------
@frappe.whitelist()
def propose_interview_dates(applicant_name, slots):
    """HOD proposes up to 3 slots. `slots` = JSON list of {date, time}."""
    _require("hod")
    import json

    if isinstance(slots, str):
        slots = json.loads(slots)
    if not slots:
        frappe.throw(_("Propose at least one date."))
    if len(slots) > 3:
        frappe.throw(_("At most 3 dates can be proposed."))

    a = _doc(applicant_name)
    if a.get("hod_decision") != "Call for Interview":
        frappe.throw(_("Decide 'Call for Interview' before proposing dates."))

    a.set("proposed_slots", [])
    for s in slots:
        a.append("proposed_slots", {
            "slot_date": s.get("date"),
            "slot_time": s.get("time"),
            "proposed_by": frappe.session.user,
        })
    a.db_set("interview_status", "Awaiting HR Confirmation")
    a.db_set("interview_status_at", now_datetime())
    a.save(ignore_permissions=True)
    frappe.db.commit()

    notifications.notify_role(
        "HR Manager", f"HOD proposed interview dates: {a.applicant_name}", a.name
    )
    return {"interview_status": "Awaiting HR Confirmation"}


@frappe.whitelist()
def confirm_interview_date(applicant_name, row_idx=None, custom_date=None):
    """HR confirms one proposed slot, or enters a different date of their own."""
    _require("hr")
    a = _doc(applicant_name)

    if custom_date:
        confirmed = custom_date
        for r in a.get("proposed_slots") or []:
            r.db_set("is_confirmed", 0)
    else:
        rows = a.get("proposed_slots") or []
        match = next((r for r in rows if str(r.idx) == str(row_idx)), None)
        if not match:
            frappe.throw(_("Proposed slot #{0} not found.").format(row_idx))
        confirmed = f"{match.slot_date} {match.slot_time or ''}".strip()
        for r in rows:
            r.db_set("is_confirmed", 1 if r.idx == match.idx else 0)

    a.db_set("interview_confirmed_date", confirmed)
    a.db_set("interview_status", "Scheduled")
    a.db_set("interview_status_at", now_datetime())
    frappe.db.commit()

    notifications.notify_department_hods(
        _department_of(a), f"Interview date confirmed: {a.applicant_name}", a.name
    )
    return {"interview_status": "Scheduled", "interview_confirmed_date": confirmed}


@frappe.whitelist()
def reschedule_interview(applicant_name):
    """HR sends a no-show back to the HOD for fresh dates. Wipes proposed/
    confirmed dates and clears interview_status (dedicated route in the original
    because it does more than a simple forward transition)."""
    _require("hr")
    a = _doc(applicant_name)
    if a.get("interview_status") != "No Show":
        frappe.throw(_("Only a 'No Show' can be rescheduled."))
    a.set("proposed_slots", [])
    a.db_set("interview_confirmed_date", None)
    a.db_set("interview_status", "")
    a.db_set("interview_status_at", now_datetime())
    a.save(ignore_permissions=True)
    frappe.db.commit()
    notifications.notify_department_hods(
        _department_of(a), f"Please propose new interview dates: {a.applicant_name}", a.name
    )
    return {"interview_status": ""}


@frappe.whitelist()
def set_reporting_date(applicant_name, reporting_date):
    """HR sets the start date (required before Hired)."""
    _require("hr")
    _doc(applicant_name).db_set("reporting_date", reporting_date)
    frappe.db.commit()
    return {"reporting_date": reporting_date}
