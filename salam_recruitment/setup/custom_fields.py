"""Custom Fields on Job Applicant.

These mirror the SQLite `candidates` table from the Salam Portal recruitment
module, so the ERPNext Job Applicant becomes a faithful system-of-record for the
same flow. Created with Frappe's idempotent `create_custom_fields` helper, so
re-running on migrate updates fields in place.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

INTERVIEW_STATUSES = [
    "",
    "Awaiting HR Confirmation",
    "Scheduled",
    "No Show",
    "Awaiting Offer",
    "Not Interested",
    "Offer Made",
    "Hired",
    "Declined",
    "Rejected",
]

JOB_APPLICANT_FIELDS = {
    "Job Applicant": [
        # --- Sourcing ---
        {"fieldname": "salam_sourcing_sb", "label": "Sourcing", "fieldtype": "Section Break", "insert_after": "country", "collapsible": 1},
        {"fieldname": "cv_source", "label": "CV Source", "fieldtype": "Select", "options": "\nJobStreet\nLinkedIn\nReferral\nWalk-in\nOther", "insert_after": "salam_sourcing_sb"},
        {"fieldname": "cv_link", "label": "CV Link (external)", "fieldtype": "Data", "options": "URL", "insert_after": "cv_source"},
        {"fieldname": "salam_sourcing_cb1", "fieldtype": "Column Break", "insert_after": "cv_link"},
        {"fieldname": "archived", "label": "Archived", "fieldtype": "Check", "insert_after": "salam_sourcing_cb1"},
        {"fieldname": "cv_text", "label": "CV Text", "fieldtype": "Long Text", "insert_after": "archived", "description": "Extracted CV text used for AI screening."},
        # --- AI screening ---
        {"fieldname": "salam_ai_sb", "label": "AI Screening", "fieldtype": "Section Break", "insert_after": "cv_text", "collapsible": 1},
        {"fieldname": "ai_score", "label": "AI Score", "fieldtype": "Int", "read_only": 1, "insert_after": "salam_ai_sb"},
        {"fieldname": "ai_grade", "label": "AI Grade", "fieldtype": "Select", "options": "\nA\nB\nC\nD", "read_only": 1, "insert_after": "ai_score"},
        {"fieldname": "ai_recommendation", "label": "AI Recommendation", "fieldtype": "Select", "options": "\nShortlist\nConsider\nReview\nReject", "read_only": 1, "insert_after": "ai_grade"},
        {"fieldname": "ai_screened_at", "label": "AI Screened At", "fieldtype": "Datetime", "read_only": 1, "insert_after": "ai_recommendation"},
        {"fieldname": "salam_ai_cb1", "fieldtype": "Column Break", "insert_after": "ai_screened_at"},
        {"fieldname": "experience_score", "label": "Experience Score", "fieldtype": "Int", "read_only": 1, "insert_after": "salam_ai_cb1"},
        {"fieldname": "skills_score", "label": "Skills Score", "fieldtype": "Int", "read_only": 1, "insert_after": "experience_score"},
        {"fieldname": "education_score", "label": "Education Score", "fieldtype": "Int", "read_only": 1, "insert_after": "skills_score"},
        {"fieldname": "salam_ai_detail_sb", "fieldtype": "Section Break", "insert_after": "education_score"},
        {"fieldname": "ai_summary", "label": "AI Summary", "fieldtype": "Small Text", "read_only": 1, "insert_after": "salam_ai_detail_sb"},
        {"fieldname": "ai_strengths", "label": "Strengths", "fieldtype": "Text", "read_only": 1, "insert_after": "ai_summary"},
        {"fieldname": "ai_red_flags", "label": "Red Flags", "fieldtype": "Text", "read_only": 1, "insert_after": "ai_strengths"},
        {"fieldname": "certifications_json", "label": "Certifications (JSON)", "fieldtype": "Code", "options": "JSON", "read_only": 1, "insert_after": "ai_red_flags"},
        {"fieldname": "interview_questions", "label": "Suggested Interview Questions", "fieldtype": "Text", "read_only": 1, "insert_after": "certifications_json"},
        # --- Cross-role redirect ---
        {"fieldname": "salam_xrole_sb", "label": "Cross-role Match", "fieldtype": "Section Break", "insert_after": "interview_questions", "collapsible": 1},
        {"fieldname": "cross_role_json", "label": "Cross-role Match (JSON)", "fieldtype": "Code", "options": "JSON", "read_only": 1, "insert_after": "salam_xrole_sb"},
        {"fieldname": "cross_role_match", "label": "Suggested Alternate Role", "fieldtype": "Link", "options": "Job Opening", "read_only": 1, "insert_after": "cross_role_json"},
        {"fieldname": "salam_xrole_cb1", "fieldtype": "Column Break", "insert_after": "cross_role_match"},
        {"fieldname": "redirected_from", "label": "Redirected From", "fieldtype": "Link", "options": "Job Applicant", "read_only": 1, "insert_after": "salam_xrole_cb1"},
        {"fieldname": "redirected_to", "label": "Redirected To", "fieldtype": "Link", "options": "Job Applicant", "read_only": 1, "insert_after": "redirected_from"},
        # --- HR decision ---
        {"fieldname": "salam_hr_sb", "label": "HR Decision", "fieldtype": "Section Break", "insert_after": "redirected_to", "collapsible": 1},
        {"fieldname": "hr_decision", "label": "HR Decision", "fieldtype": "Select", "options": "\npushed", "read_only": 1, "insert_after": "salam_hr_sb"},
        {"fieldname": "hr_pushed_at", "label": "Pushed to HOD At", "fieldtype": "Datetime", "read_only": 1, "insert_after": "hr_decision"},
        {"fieldname": "hr_override", "label": "HR Override", "fieldtype": "Check", "insert_after": "hr_pushed_at"},
        {"fieldname": "hr_override_reason", "label": "HR Override Reason", "fieldtype": "Small Text", "depends_on": "hr_override", "insert_after": "hr_override"},
        {"fieldname": "salam_hr_cb1", "fieldtype": "Column Break", "insert_after": "hr_override_reason"},
        {"fieldname": "hr_notes", "label": "HR Notes", "fieldtype": "Text", "insert_after": "salam_hr_cb1"},
        {"fieldname": "sla_days_pending", "label": "SLA Days Pending", "fieldtype": "Int", "read_only": 1, "insert_after": "hr_notes", "description": "Working days since pushed to HOD. Recalculated daily."},
        # --- HOD decision ---
        {"fieldname": "salam_hod_sb", "label": "HOD Decision", "fieldtype": "Section Break", "insert_after": "sla_days_pending", "collapsible": 1},
        {"fieldname": "hod_decision", "label": "HOD Decision", "fieldtype": "Select", "options": "\nCall for Interview\nHold\nReject", "read_only": 1, "insert_after": "salam_hod_sb"},
        {"fieldname": "hod_decided_at", "label": "HOD Decided At", "fieldtype": "Datetime", "read_only": 1, "insert_after": "hod_decision"},
        {"fieldname": "salam_hod_cb1", "fieldtype": "Column Break", "insert_after": "hod_decided_at"},
        {"fieldname": "hod_notes", "label": "HOD Notes", "fieldtype": "Small Text", "insert_after": "salam_hod_cb1"},
        # --- Interview ---
        {"fieldname": "salam_iv_sb", "label": "Interview", "fieldtype": "Section Break", "insert_after": "hod_notes", "collapsible": 1},
        {"fieldname": "interview_status", "label": "Interview Status", "fieldtype": "Select", "options": "\n".join(INTERVIEW_STATUSES), "read_only": 1, "insert_after": "salam_iv_sb"},
        {"fieldname": "interview_status_at", "label": "Interview Status At", "fieldtype": "Datetime", "read_only": 1, "insert_after": "interview_status"},
        {"fieldname": "proposed_slots", "label": "Proposed Slots", "fieldtype": "Table", "options": "Proposed Interview Slot", "insert_after": "interview_status_at", "description": "HOD proposes up to 3 slots; HR confirms one."},
        {"fieldname": "salam_iv_cb1", "fieldtype": "Column Break", "insert_after": "proposed_slots"},
        {"fieldname": "interview_confirmed_date", "label": "Interview Confirmed Date", "fieldtype": "Datetime", "read_only": 1, "insert_after": "salam_iv_cb1"},
        {"fieldname": "reporting_date", "label": "Reporting / Start Date", "fieldtype": "Date", "read_only": 1, "insert_after": "interview_confirmed_date"},
    ]
}


def make_custom_fields():
    create_custom_fields(JOB_APPLICANT_FIELDS, update=True)
    frappe.db.commit()
