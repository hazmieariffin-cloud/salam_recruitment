app_name = "salam_recruitment"
app_title = "Salam Recruitment"
app_publisher = "Salam Alliance"
app_description = "AI CV screening, cross-role redirect, multi-department HOD routing and interview date-negotiation on top of Frappe HR recruitment."
app_email = "it@salam.example"
app_license = "mit"

# Requires the Frappe HR (hrms) app to be installed on the site.
required_apps = ["frappe/hrms"]

# ---------------------------------------------------------------------------
# Install / migrate hooks
# ---------------------------------------------------------------------------
# after_install runs once on `bench install-app salam_recruitment`.
# after_migrate re-applies the custom fields & workflow so they survive
# `bench migrate` and stay idempotent (create_custom_fields updates in place).
after_install = "salam_recruitment.setup.install.after_install"
after_migrate = "salam_recruitment.setup.install.after_migrate"

# ---------------------------------------------------------------------------
# Client scripts — "Run AI Screening" / "Confirm Slot" buttons on Job Applicant
# ---------------------------------------------------------------------------
doctype_js = {
    "Job Applicant": "public/js/job_applicant.js",
}

# ---------------------------------------------------------------------------
# Scheduled tasks
# ---------------------------------------------------------------------------
scheduler_events = {
    "daily": [
        "salam_recruitment.tasks.recompute_sla_pending",
    ],
}

# ---------------------------------------------------------------------------
# Document events
# ---------------------------------------------------------------------------
# When an Interview Feedback is submitted, push the outcome back onto the
# Job Applicant so the workflow has a single source of truth.
doc_events = {
    "Interview Feedback": {
        "on_submit": "salam_recruitment.api.interview.on_interview_feedback_submit",
    },
}

# Fixtures: export the workflow + custom roles created by this app so they can
# be version-controlled. Custom fields are created in code (setup/custom_fields)
# rather than as fixtures so they read clearly in the repo.
fixtures = [
    {"dt": "Workflow", "filters": [["name", "=", "Job Applicant Recruitment"]]},
    {"dt": "Role", "filters": [["name", "in", ["Recruitment HOD"]]]},
]
