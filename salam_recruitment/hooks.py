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

# Fixtures: export the custom role so it is version-controlled. Custom fields
# and the (now removed) workflow are handled in code, not as fixtures.
fixtures = [
    {"dt": "Role", "filters": [["name", "in", ["Recruitment HOD"]]]},
]
