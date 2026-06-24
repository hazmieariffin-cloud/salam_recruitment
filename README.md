# Salam Recruitment

A custom Frappe app that bolts onto Frappe HR's native recruitment pipeline
(Job Opening → Job Applicant → Interview → Interview Feedback → Job Offer) and
adds the pieces that don't exist natively:

- **AI CV screening** — scores a Job Applicant against its Job Opening using the
  Anthropic API (same key/conventions as the existing `salam_chat` app).
- **Cross-role redirect** — clone a candidate into a different Job Opening,
  cross-linked via `redirected_from` / `redirected_to`.
- **Multi-department HOD routing** — a role-gated Workflow on Job Applicant
  (department scoping is handled by native **User Permission**, no code).
- **Interview date negotiation** — HOD proposes slots in a child table, HR
  confirms one, which creates the native Interview record.
- **SLA badge** — working-days-pending counter recomputed daily, holiday-aware.

This replaces the old Flask/SQLite recruitment module. See the migration plan
for the full feature-by-feature mapping.

## Why a custom app and not Server Scripts

Frappe Server Scripts run under RestrictedPython: you can't `import anthropic`
or make outbound HTTP calls. The AI screening therefore lives in a proper
`@frappe.whitelist()` method that enqueues a background job — see
`api/screening.py`.

## Before you install — confirm your version

Field/doctype names differ slightly between Frappe HR v14 and v15. Run this on
the server and tell me the output if anything below needs adjusting:

```bash
bench version --format plain | grep -E 'frappe|hrms'
```

This app targets **v16** (confirmed: `frappe 16.22.0 version-16`). The
framework APIs it uses are stable across v14–v16. The only version-sensitive
spot is the Interview Feedback `result` field values, handled defensively in
`api/interview.py::on_interview_feedback_submit`.

**Prerequisite:** Frappe HR (`hrms`) must be installed first — it owns the
Job Applicant / Job Opening / Interview doctypes this app extends. Check with
`bench --site <yoursite> list-apps`; if `hrms` is absent:

```bash
bench get-app hrms
bench --site <yoursite> install-app hrms
```

## Install

```bash
# from your bench directory
cd ~/frappe-bench
cp -r /path/to/salam_recruitment apps/salam_recruitment   # or: bench get-app <git-url>
bench setup requirements                                    # installs anthropic
bench --site <yoursite> install-app salam_recruitment
bench --site <yoursite> migrate
bench --site <yoursite> clear-cache
bench restart                                               # picks up the new scheduler + worker code
```

`required_apps` enforces that **hrms** (Frappe HR) is installed first.

## Configure the API key

Add to `sites/<yoursite>/site_config.json` (never hardcode it):

```json
{
  "claude_api_key": "sk-ant-..."
}
```

This is the same key name `salam_chat` already uses, so if that app works this
is already set.

## Post-install setup (one-time, in the UI)

1. **HOD scoping** — for each HOD user, add one **User Permission** row per
   department: User Permission → user = `hod@salam...`, Allow = `Department`,
   For Value = `Operations` (repeat per department). Assign them the
   **Recruitment HOD** role (created by this app).
2. **Interview Round** — create at least one Interview Round; `confirm_slot`
   picks the first one as a default when creating the Interview.
3. **Holiday List** — set a default Holiday List (HR Settings) so the SLA
   counter skips public holidays.
4. **Notifications** — configure the four native **Notification** docs from §5
   of the plan (workflow-transition triggered). Not shipped as fixtures so you
   can tune recipients per your org.

## What's where

| Path | Purpose |
|---|---|
| `setup/custom_fields.py` | All §2 Custom Fields on Job Applicant (idempotent) |
| `setup/workflow.py` | Role-gated Workflow + `Recruitment HOD` role |
| `setup/install.py` | `after_install` / `after_migrate` entry points |
| `api/screening.py` | `run_ai_screening` (whitelisted) + enqueued worker |
| `api/redirect.py` | `redirect_to_role` cross-role clone |
| `api/interview.py` | `confirm_slot` + Interview Feedback → workflow sync |
| `tasks.py` | daily SLA recompute (holiday-aware) |
| `public/js/job_applicant.js` | "Run AI Screening" / "Redirect" / "Confirm Slot" buttons |
| `…/doctype/proposed_interview_slot/` | child table for date negotiation |

## Things to fill in / verify

- **CV text source.** `screening.py::_build_user_prompt` reads CV text from
  `cover_letter` (or a `resume_attachment_text` custom field if you add one).
  If you store CVs only as PDF attachments, add extraction (OCR/parse) into a
  field and point the prompt at it.
- **Screening prompt.** `SCREENING_SYSTEM_PROMPT` was authored from your §2
  field schema — swap in the exact wording from the old Flask app if you want
  identical scoring behaviour.
- **Workflow ↔ Interview source of truth.** The Workflow owns the lifecycle;
  Interview Feedback writes back via the `doc_events` hook. Test the transition
  mapping against your Interview Feedback `result` values.
- **Test on staging first**, then import existing candidate data via Data
  Import once the custom fields exist.
