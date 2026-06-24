"""AI CV screening for Job Applicant.

Why a custom app and not a Server Script:
  Frappe Server Scripts run under RestrictedPython -- you cannot `import
  anthropic`/`requests` or make outbound HTTP calls there. Real integration
  logic belongs in a proper @frappe.whitelist() method, which is what this is.

Flow:
  Job Applicant form button "Run AI Screening"
    -> run_ai_screening (whitelisted, returns immediately)
      -> frappe.enqueue(_screen_applicant)          # background worker
        -> Anthropic API call (can take many seconds)
          -> parse JSON -> db_set the §2 fields -> publish realtime "done"

The API key lives in site_config.json as `claude_api_key` (same key the
salam_chat app already uses). Never hardcode it.
"""

import json

import frappe
from frappe import _
from frappe.utils import now_datetime

MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 1500

# The screener must return exactly this JSON shape. Keep keys aligned with the
# custom fieldnames in setup/custom_fields.py.
SCREENING_SYSTEM_PROMPT = """\
You are a recruitment screening assistant for Salam Alliance, a Malaysian
healthcare clinic group. You are given a job opening and a candidate's CV.
Score the candidate's fit for THIS role.

Return ONLY a single JSON object (no markdown, no backticks, no prose) with
exactly these keys:

{
  "score": <int 0-100, overall fit>,
  "grade": "<A|B|C|D>",
  "recommendation": "<Shortlist|Consider|Review|Reject>",
  "summary": "<2-3 sentence overall summary>",
  "strengths": "<bullet-style newline-separated strengths>",
  "red_flags": "<bullet-style newline-separated concerns, or 'None'>",
  "experience_score": <int 0-100>,
  "skills_score": <int 0-100>,
  "education_score": <int 0-100>,
  "certifications": [<list of cert names found in the CV, may be empty>],
  "interview_questions": "<3-5 suggested interview questions, newline-separated>"
}

Scoring guidance:
- Grade A = 80-100, B = 65-79, C = 50-64, D = below 50.
- Recommendation should be consistent with the grade.
- Be specific and evidence-based; cite what the CV actually says.
"""


def _build_user_prompt(applicant, job):
    job_desc = (job.get("description") or "").strip() if job else ""
    job_title = (job.get("job_title") or applicant.get("job_title") or "").strip()
    cv_text = (applicant.get("resume_attachment_text") or applicant.get("cover_letter") or "").strip()

    # `resume_attachment_text` is not a native field. If you OCR/extract resume
    # text into a custom field, point this at it. Otherwise paste CV text into
    # the cover_letter field, or extend this to read the attachment.
    return (
        f"JOB TITLE: {job_title}\n\n"
        f"JOB DESCRIPTION:\n{job_desc or '(none provided)'}\n\n"
        f"CANDIDATE: {applicant.get('applicant_name')}\n"
        f"CANDIDATE CV / NOTES:\n{cv_text or '(no CV text on record)'}\n"
    )


@frappe.whitelist()
def run_ai_screening(applicant_name):
    """Whitelisted trigger called by the form button. Returns immediately;
    the actual API call runs in a background job."""
    if not frappe.db.exists("Job Applicant", applicant_name):
        frappe.throw(_("Job Applicant {0} not found").format(applicant_name))

    frappe.enqueue(
        "salam_recruitment.api.screening._screen_applicant",
        queue="long",
        timeout=180,
        job_name=f"ai_screen::{applicant_name}",
        applicant_name=applicant_name,
        enqueue_after_commit=True,
    )
    return {"status": "queued", "applicant": applicant_name}


def _screen_applicant(applicant_name):
    """Background worker. Runs in a normal Python context (not RestrictedPython),
    so the anthropic SDK is available."""
    import anthropic

    applicant = frappe.get_doc("Job Applicant", applicant_name)

    job = None
    if applicant.get("job_title") and frappe.db.exists("Job Opening", applicant.job_title):
        job = frappe.get_doc("Job Opening", applicant.job_title).as_dict()

    api_key = frappe.conf.get("claude_api_key")
    if not api_key:
        frappe.log_error("claude_api_key missing from site_config.json", "Salam Recruitment screening")
        _notify(applicant_name, "AI screening failed: API key not configured.", indicator="red")
        return

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SCREENING_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _build_user_prompt(applicant.as_dict(), job)}],
        )
        raw = "".join(b.text for b in message.content if b.type == "text").strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Salam Recruitment screening")
        _notify(applicant_name, "AI screening failed. See Error Log.", indicator="red")
        return

    _apply_result(applicant_name, result)
    _notify(applicant_name, "AI screening complete.", indicator="green")


def _apply_result(applicant_name, result):
    """Persist parsed fields. db_set on a fresh doc avoids a full validate/save
    cycle and is safe for read-only fields."""
    doc = frappe.get_doc("Job Applicant", applicant_name)

    def _int(key):
        try:
            return int(result.get(key) or 0)
        except (TypeError, ValueError):
            return 0

    doc.db_set("ai_score", _int("score"))
    doc.db_set("ai_grade", (result.get("grade") or "").strip()[:1])
    doc.db_set("ai_recommendation", (result.get("recommendation") or "").strip())
    doc.db_set("ai_summary", result.get("summary") or "")
    doc.db_set("ai_strengths", result.get("strengths") or "")
    doc.db_set("ai_red_flags", result.get("red_flags") or "")
    doc.db_set("experience_score", _int("experience_score"))
    doc.db_set("skills_score", _int("skills_score"))
    doc.db_set("education_score", _int("education_score"))
    doc.db_set("certifications_json", json.dumps(result.get("certifications") or [], indent=2))
    doc.db_set("interview_questions", result.get("interview_questions") or "")
    doc.db_set("ai_screened_at", now_datetime())
    frappe.db.commit()


def _notify(applicant_name, message, indicator="blue"):
    """Realtime toast to whoever is viewing the doc, plus a desk notification."""
    frappe.publish_realtime(
        event="salam_screening_done",
        message={"applicant": applicant_name, "message": message, "indicator": indicator},
        doctype="Job Applicant",
        docname=applicant_name,
    )
