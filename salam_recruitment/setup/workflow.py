"""Role-gated Workflow on Job Applicant.

This replaces the INTERVIEW_TRANSITIONS dict from the old recruitment.py: the
state machine and who may make each transition are declared here instead of in
Python. Frappe enforces the role conditions at save time.

States:
    Open -> Pushed to HOD -> HOD Reviewing -> Interview Proposed
         -> Interview Confirmed -> Interview Done -> Offer -> Hired
    (Rejected is reachable from any review state.)

Roles:
    "HR Manager"      -- ships with Frappe HR
    "Recruitment HOD" -- created by this app (see ensure_roles)
"""

import frappe

WORKFLOW_NAME = "Job Applicant Recruitment"
WORKFLOW_STATE_FIELD = "workflow_state"

# (state, doc_status, style) -- doc_status 0 = Draft/editable for all these.
STATES = [
    ("Open", 0, "Primary"),
    ("Pushed to HOD", 0, "Warning"),
    ("HOD Reviewing", 0, "Warning"),
    ("Interview Proposed", 0, "Info"),
    ("Interview Confirmed", 0, "Info"),
    ("Interview Done", 0, "Info"),
    ("Offer", 0, "Success"),
    ("Hired", 0, "Success"),
    ("Rejected", 0, "Danger"),
]

# (from_state, action, to_state, allowed_role)
TRANSITIONS = [
    ("Open", "Push to HOD", "Pushed to HOD", "HR Manager"),
    ("Pushed to HOD", "Start Review", "HOD Reviewing", "Recruitment HOD"),
    ("HOD Reviewing", "Propose Interview", "Interview Proposed", "Recruitment HOD"),
    ("Interview Proposed", "Confirm Interview", "Interview Confirmed", "HR Manager"),
    ("Interview Confirmed", "Mark Interview Done", "Interview Done", "HR Manager"),
    ("Interview Done", "Make Offer", "Offer", "HR Manager"),
    ("Offer", "Mark Hired", "Hired", "HR Manager"),
    # Rejection paths
    ("HOD Reviewing", "Reject", "Rejected", "Recruitment HOD"),
    ("Interview Proposed", "Reject", "Rejected", "HR Manager"),
    ("Interview Done", "Reject", "Rejected", "HR Manager"),
    ("Pushed to HOD", "Reject", "Rejected", "HR Manager"),
]


def ensure_roles():
    if not frappe.db.exists("Role", "Recruitment HOD"):
        frappe.get_doc(
            {
                "doctype": "Role",
                "role_name": "Recruitment HOD",
                "desk_access": 1,
            }
        ).insert(ignore_permissions=True)


def ensure_workflow_states():
    """Workflow State / Action are master records referenced by the Workflow."""
    for state, _docstatus, style in STATES:
        if not frappe.db.exists("Workflow State", state):
            frappe.get_doc(
                {"doctype": "Workflow State", "workflow_state_name": state, "style": style}
            ).insert(ignore_permissions=True)
    for _from, action, _to, _role in TRANSITIONS:
        if not frappe.db.exists("Workflow Action Master", action):
            frappe.get_doc(
                {"doctype": "Workflow Action Master", "workflow_action_name": action}
            ).insert(ignore_permissions=True)


def make_workflow():
    ensure_roles()
    ensure_workflow_states()

    if frappe.db.exists("Workflow", WORKFLOW_NAME):
        doc = frappe.get_doc("Workflow", WORKFLOW_NAME)
        doc.states = []
        doc.transitions = []
    else:
        doc = frappe.new_doc("Workflow")
        doc.workflow_name = WORKFLOW_NAME

    doc.document_type = "Job Applicant"
    doc.workflow_state_field = WORKFLOW_STATE_FIELD
    doc.is_active = 1
    doc.send_email_alert = 0

    for state, docstatus, style in STATES:
        doc.append(
            "states",
            {
                "state": state,
                "doc_status": docstatus,
                "style": style,
                # Both roles can sit on a state; transitions are what's gated.
                "allow_edit": "HR Manager",
            },
        )

    for from_state, action, to_state, role in TRANSITIONS:
        doc.append(
            "transitions",
            {
                "state": from_state,
                "action": action,
                "next_state": to_state,
                "allowed": role,
                "allow_self_approval": 1,
            },
        )

    doc.save(ignore_permissions=True)
    frappe.db.commit()
