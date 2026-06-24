"""Custom Fields added to Job Applicant.

These mirror the SQLite `candidates` columns from the old Flask app (see the
migration plan, section 2). They are created with Frappe's
`create_custom_fields` helper, which is idempotent: running it again updates the
field in place rather than erroring, so it is safe to call from both
after_install and after_migrate.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

# Keep this list in dependency order. `insert_after` chains the fields so the
# Job Applicant form renders them as a clean, grouped section.
JOB_APPLICANT_FIELDS = {
    "Job Applicant": [
        # --- Sourcing -------------------------------------------------------
        {
            "fieldname": "salam_sourcing_sb",
            "label": "Sourcing",
            "fieldtype": "Section Break",
            "insert_after": "country",
            "collapsible": 1,
        },
        {
            "fieldname": "cv_source",
            "label": "CV Source",
            "fieldtype": "Select",
            "options": "\nJobStreet\nLinkedIn\nReferral\nWalk-in\nOther",
            "insert_after": "salam_sourcing_sb",
        },
        {
            "fieldname": "cv_link",
            "label": "CV Link (external)",
            "fieldtype": "Data",
            "options": "URL",
            "description": "Drive / SharePoint link, in addition to the resume attachment.",
            "insert_after": "cv_source",
        },
        {
            "fieldname": "archived",
            "label": "Archived",
            "fieldtype": "Check",
            "insert_after": "cv_link",
        },
        # --- AI screening ---------------------------------------------------
        {
            "fieldname": "salam_ai_sb",
            "label": "AI Screening",
            "fieldtype": "Section Break",
            "insert_after": "archived",
            "collapsible": 1,
        },
        {
            "fieldname": "ai_score",
            "label": "AI Score",
            "fieldtype": "Int",
            "read_only": 1,
            "description": "0-100 overall match score from the AI screener.",
            "insert_after": "salam_ai_sb",
        },
        {
            "fieldname": "ai_grade",
            "label": "AI Grade",
            "fieldtype": "Select",
            "options": "\nA\nB\nC\nD",
            "read_only": 1,
            "insert_after": "ai_score",
        },
        {
            "fieldname": "ai_recommendation",
            "label": "AI Recommendation",
            "fieldtype": "Select",
            "options": "\nShortlist\nConsider\nReview\nReject",
            "read_only": 1,
            "insert_after": "ai_grade",
        },
        {
            "fieldname": "ai_screened_at",
            "label": "AI Screened At",
            "fieldtype": "Datetime",
            "read_only": 1,
            "insert_after": "ai_recommendation",
        },
        {
            "fieldname": "salam_ai_cb1",
            "fieldtype": "Column Break",
            "insert_after": "ai_screened_at",
        },
        {
            "fieldname": "experience_score",
            "label": "Experience Score",
            "fieldtype": "Int",
            "read_only": 1,
            "insert_after": "salam_ai_cb1",
        },
        {
            "fieldname": "skills_score",
            "label": "Skills Score",
            "fieldtype": "Int",
            "read_only": 1,
            "insert_after": "experience_score",
        },
        {
            "fieldname": "education_score",
            "label": "Education Score",
            "fieldtype": "Int",
            "read_only": 1,
            "insert_after": "skills_score",
        },
        {
            "fieldname": "salam_ai_detail_sb",
            "fieldtype": "Section Break",
            "insert_after": "education_score",
        },
        {
            "fieldname": "ai_summary",
            "label": "AI Summary",
            "fieldtype": "Small Text",
            "read_only": 1,
            "insert_after": "salam_ai_detail_sb",
        },
        {
            "fieldname": "ai_strengths",
            "label": "Strengths",
            "fieldtype": "Text",
            "read_only": 1,
            "insert_after": "ai_summary",
        },
        {
            "fieldname": "ai_red_flags",
            "label": "Red Flags",
            "fieldtype": "Text",
            "read_only": 1,
            "insert_after": "ai_strengths",
        },
        {
            "fieldname": "certifications_json",
            "label": "Certifications (JSON)",
            "fieldtype": "Code",
            "options": "JSON",
            "read_only": 1,
            "insert_after": "ai_red_flags",
        },
        {
            "fieldname": "interview_questions",
            "label": "Suggested Interview Questions",
            "fieldtype": "Text",
            "read_only": 1,
            "insert_after": "certifications_json",
        },
        # --- Cross-role redirect -------------------------------------------
        {
            "fieldname": "salam_xrole_sb",
            "label": "Cross-role Match",
            "fieldtype": "Section Break",
            "insert_after": "interview_questions",
            "collapsible": 1,
        },
        {
            "fieldname": "cross_role_match",
            "label": "Suggested Alternate Role",
            "fieldtype": "Link",
            "options": "Job Opening",
            "read_only": 1,
            "insert_after": "salam_xrole_sb",
        },
        {
            "fieldname": "cross_role_match_score",
            "label": "Alternate Role Score",
            "fieldtype": "Int",
            "read_only": 1,
            "insert_after": "cross_role_match",
        },
        {
            "fieldname": "salam_xrole_cb1",
            "fieldtype": "Column Break",
            "insert_after": "cross_role_match_score",
        },
        {
            "fieldname": "redirected_from",
            "label": "Redirected From",
            "fieldtype": "Link",
            "options": "Job Applicant",
            "read_only": 1,
            "insert_after": "salam_xrole_cb1",
        },
        {
            "fieldname": "redirected_to",
            "label": "Redirected To",
            "fieldtype": "Link",
            "options": "Job Applicant",
            "read_only": 1,
            "insert_after": "redirected_from",
        },
        # --- HR decision / HOD routing -------------------------------------
        {
            "fieldname": "salam_routing_sb",
            "label": "HR / HOD Routing",
            "fieldtype": "Section Break",
            "insert_after": "redirected_to",
            "collapsible": 1,
        },
        {
            "fieldname": "hr_override",
            "label": "HR Override",
            "fieldtype": "Check",
            "insert_after": "salam_routing_sb",
        },
        {
            "fieldname": "hr_override_reason",
            "label": "HR Override Reason",
            "fieldtype": "Small Text",
            "depends_on": "hr_override",
            "mandatory_depends_on": "hr_override",
            "insert_after": "hr_override",
        },
        {
            "fieldname": "salam_routing_cb1",
            "fieldtype": "Column Break",
            "insert_after": "hr_override_reason",
        },
        {
            "fieldname": "pushed_to_hod_at",
            "label": "Pushed to HOD At",
            "fieldtype": "Datetime",
            "read_only": 1,
            "insert_after": "salam_routing_cb1",
        },
        {
            "fieldname": "sla_days_pending",
            "label": "SLA Days Pending",
            "fieldtype": "Int",
            "read_only": 1,
            "description": "Working days since the applicant was pushed to the HOD. "
            "Recalculated daily by a scheduled job.",
            "insert_after": "pushed_to_hod_at",
        },
        # --- Interview date negotiation ------------------------------------
        {
            "fieldname": "salam_slots_sb",
            "label": "Proposed Interview Slots",
            "fieldtype": "Section Break",
            "insert_after": "sla_days_pending",
            "collapsible": 1,
        },
        {
            "fieldname": "proposed_slots",
            "label": "Proposed Slots",
            "fieldtype": "Table",
            "options": "Proposed Interview Slot",
            "description": "HOD proposes slots here; HR confirms one, which creates the Interview record.",
            "insert_after": "salam_slots_sb",
        },
        {
            "fieldname": "confirmed_interview",
            "label": "Confirmed Interview",
            "fieldtype": "Link",
            "options": "Interview",
            "read_only": 1,
            "insert_after": "proposed_slots",
        },
    ]
}


def make_custom_fields():
    create_custom_fields(JOB_APPLICANT_FIELDS, update=True)
    frappe.db.commit()
