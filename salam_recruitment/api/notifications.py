"""Native notifications, replacing the recruitment_notifications table + bell.

The old module inserted rows into recruitment_notifications and merged them into
a custom bell. In ERPNext we create native **Notification Log** entries instead,
which show up in Frappe's existing bell with zero custom merge logic.

HOD recipients are always resolved server-side from the department (via User
Permission), never trusted from the client -- same rule as the old
_hod_emails_for_department.
"""

import frappe


def _make_log(user, subject, applicant_name):
    """One Notification Log entry -> appears in the user's bell."""
    if not user:
        return
    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "for_user": user,
            "type": "Alert",
            "subject": subject,
            "document_type": "Job Applicant",
            "document_name": applicant_name,
        }
    ).insert(ignore_permissions=True)


def hr_users():
    """All enabled users with the HR Manager role."""
    return [
        u.parent
        for u in frappe.get_all(
            "Has Role",
            filters={"role": "HR Manager", "parenttype": "User"},
            fields=["parent"],
        )
        if frappe.db.get_value("User", u.parent, "enabled")
    ]


def hods_for_department(department):
    """Users scoped to `department` via User Permission who hold Recruitment HOD.

    This is the ERPNext equivalent of recruitment_hod_departments: one User
    Permission row per (user, department) pair.
    """
    if not department:
        return []
    scoped = {
        p.user
        for p in frappe.get_all(
            "User Permission",
            filters={"allow": "Department", "for_value": department},
            fields=["user"],
        )
    }
    hod_role_users = {
        u.parent
        for u in frappe.get_all(
            "Has Role",
            filters={"role": "Recruitment HOD", "parenttype": "User"},
            fields=["parent"],
        )
    }
    return list(scoped & hod_role_users)


def notify_role(role, subject, applicant_name):
    if role == "HR Manager":
        for u in hr_users():
            _make_log(u, subject, applicant_name)


def notify_department_hods(department, subject, applicant_name):
    for u in hods_for_department(department):
        _make_log(u, subject, applicant_name)


@frappe.whitelist()
def notify_hod_shortlist(department, applicant_names):
    """HR action: email/notify the department's HOD(s) about a shortlist.
    Recipients are derived from the department server-side."""
    import json

    if isinstance(applicant_names, str):
        applicant_names = json.loads(applicant_names)
    names = ", ".join(
        frappe.db.get_value("Job Applicant", a, "applicant_name") or a for a in applicant_names
    )
    subject = f"Shortlisted candidates for review: {names}"
    recipients = hods_for_department(department)
    for u in recipients:
        _make_log(u, subject, applicant_names[0] if applicant_names else None)
    return {"notified": recipients}
