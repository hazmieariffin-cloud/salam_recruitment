"""Cross-role redirect.

Mirrors the old Flask behaviour: rather than mutating the existing applicant
into a different role (the self-reference bug that was already fixed), we create
a NEW Job Applicant linked to the target Job Opening and cross-link the two via
redirected_from / redirected_to.
"""

import frappe
from frappe import _


@frappe.whitelist()
def redirect_to_role(applicant_name, target_job_opening, copy_screening=0):
    """Create a new Job Applicant for `target_job_opening`, cloned from
    `applicant_name`, and cross-link them."""
    if not frappe.db.exists("Job Applicant", applicant_name):
        frappe.throw(_("Job Applicant {0} not found").format(applicant_name))
    if not frappe.db.exists("Job Opening", target_job_opening):
        frappe.throw(_("Job Opening {0} not found").format(target_job_opening))

    src = frappe.get_doc("Job Applicant", applicant_name)

    new = frappe.new_doc("Job Applicant")
    new.applicant_name = src.applicant_name
    new.email_id = src.get("email_id")
    new.phone_number = src.get("phone_number")
    new.country = src.get("country")
    new.job_title = target_job_opening
    new.cover_letter = src.get("cover_letter")
    # carry sourcing info
    new.cv_source = src.get("cv_source")
    new.cv_link = src.get("cv_link")
    new.redirected_from = applicant_name

    if frappe.utils.cint(copy_screening):
        for f in (
            "ai_score", "ai_grade", "ai_recommendation", "ai_summary",
            "ai_strengths", "ai_red_flags", "experience_score", "skills_score",
            "education_score", "certifications_json", "interview_questions",
            "ai_screened_at",
        ):
            new.set(f, src.get(f))

    new.insert(ignore_permissions=True)

    src.db_set("redirected_to", new.name)
    frappe.db.commit()

    return {"new_applicant": new.name}
