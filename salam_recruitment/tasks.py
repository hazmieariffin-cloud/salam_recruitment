"""Scheduled jobs."""

import frappe
from frappe.utils import getdate, now_datetime


def recompute_sla_pending():
    """Daily: recompute working-days pending for every applicant still sitting
    with the HOD. Respects the company Holiday List rather than a hardcoded
    Mon-Fri, so public holidays don't inflate the SLA."""
    open_states = ("Pushed to HOD", "HOD Reviewing")
    applicants = frappe.get_all(
        "Job Applicant",
        filters={"workflow_state": ["in", open_states], "pushed_to_hod_at": ["is", "set"]},
        fields=["name", "pushed_to_hod_at"],
    )
    if not applicants:
        return

    holidays = _get_holiday_dates()
    today = getdate(now_datetime())

    for a in applicants:
        start = getdate(a.pushed_to_hod_at)
        days = _working_days_between(start, today, holidays)
        frappe.db.set_value("Job Applicant", a.name, "sla_days_pending", days, update_modified=False)

    frappe.db.commit()


def _get_holiday_dates():
    """All holiday dates from the default Holiday List, as a set."""
    hl = frappe.db.get_single_value("HR Settings", "default_holiday_list") if frappe.db.exists(
        "DocType", "HR Settings"
    ) else None
    if not hl:
        hl = frappe.db.get_value("Holiday List", {}, "name")
    if not hl:
        return set()
    rows = frappe.get_all("Holiday", filters={"parent": hl}, fields=["holiday_date"])
    return {getdate(r.holiday_date) for r in rows}


def _working_days_between(start, end, holidays):
    if end <= start:
        return 0
    days = 0
    cur = start
    one = frappe.utils.add_days
    while cur < end:
        cur = getdate(one(cur, 1))
        if cur.weekday() < 5 and cur not in holidays:  # Mon-Fri, not a holiday
            days += 1
    return days
