"""Roles for the recruitment module.

NOTE: This module previously created a linear Frappe Workflow. That was the
wrong model for the Salam flow (which uses three independent status fields and
the INTERVIEW_TRANSITIONS table in transitions.py), so the Workflow has been
removed. Only the custom role is created here now.

If a site already has the old "Job Applicant Recruitment" Workflow installed,
remove it once (see README "Removing the old workflow").
"""

import frappe

OLD_WORKFLOW_NAME = "Job Applicant Recruitment"


def ensure_roles():
    if not frappe.db.exists("Role", "Recruitment HOD"):
        frappe.get_doc(
            {"doctype": "Role", "role_name": "Recruitment HOD", "desk_access": 1}
        ).insert(ignore_permissions=True)
    frappe.db.commit()


def remove_old_workflow():
    """Idempotently deactivate/delete the obsolete linear workflow if present."""
    if frappe.db.exists("Workflow", OLD_WORKFLOW_NAME):
        frappe.db.set_value("Workflow", OLD_WORKFLOW_NAME, "is_active", 0)
        frappe.delete_doc("Workflow", OLD_WORKFLOW_NAME, ignore_permissions=True, force=True)
        frappe.db.commit()
