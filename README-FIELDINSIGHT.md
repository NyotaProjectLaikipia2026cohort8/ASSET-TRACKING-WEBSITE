# FieldInsight — SRHR Asset & Research Intelligence

This upgrade is additive. The original SRHR toolkit and its interview/facility-assessment content remain in `index.html`; the new workspace is inserted at the top. It provides a premium dashboard, asset register preview, research upload interface, county report discovery and clearly separated sponsored placements.

## What is implemented in this repository

- Responsive FieldInsight workspace styling in `assets/css/srhr-platform.css`.
- Browser interactions in `assets/js/srhr-platform.js`: asset preview search/filter, CSV export, local preview registration, Python upload and county-report links.
- Public endpoint placeholders in `assets/js/srhr-config.js` (no secrets belong here).
- Python FastAPI service in `research-api/`: PDF/DOCX/TXT text extraction, county/theme classification, indexed report metadata, HTML evidence briefs and downloadable text-based PDFs.
- Apps Script starter backend in `apps-script/Code.gs`: assets, movements, maintenance, checkpoints and audit log sheets with Google-account allowlisting.

## 1. Google Sheets + Apps Script

1. Create a dedicated Google Spreadsheet for this project; do not reuse the unrelated payroll spreadsheet.
2. Open Extensions → Apps Script and paste `apps-script/Code.gs` into `Code.gs`.
3. In Project Settings → Script Properties, add:
   - `SPREADSHEET_ID`: the ID of the dedicated spreadsheet.
   - `ALLOWED_EMAILS`: comma-separated Google accounts allowed to administer the asset register.
4. Run `setup()` once from the editor and approve the requested spreadsheet permissions.
5. Deploy → New deployment → Web app. Set **Execute as: User accessing the web app** and restrict access to the organisation's Google accounts. Do not deploy the asset database anonymously.
6. Copy the deployed `/exec` URL into `assets/js/srhr-config.js` as `APPS_SCRIPT_URL`.

Apps Script identity and CORS behaviour must be tested with the actual Google Workspace accounts. For external researchers, expose only approved public report URLs—not the asset register or raw respondent-level data.

## 2. Python document analysis service

The service requires Python 3.12 and persistent storage. It supports searchable PDF, DOCX and TXT files up to 20 MB. Scanned PDFs need OCR before upload; the service deliberately reports when it cannot extract usable text rather than pretending to analyse a scan.

Local run:

```bash
cd research-api
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Set deployment environment variables from `.env.example`. Use a persistent volume for `SRHR_DATA_DIR`; ephemeral serverless filesystems will lose uploaded documents and the SQLite index. Configure `SRHR_ALLOWED_ORIGINS` to the exact deployed website origin and `PUBLIC_API_URL` to the HTTPS API origin. Then set `PYTHON_API_URL` in `assets/js/srhr-config.js`.

The API has an optional bearer-token guard. Do not put a bearer token in public JavaScript. For a public GitHub Pages frontend, put the Python service behind Cloudflare Access or a Cloudflare Worker proxy that authenticates the user and forwards requests server-side. Keep upload storage private; publish only reviewed report outputs. Configure rate limits, file scanning, backups and retention before production.

## 3. Cloudflare deployment pattern

Recommended production path: browser → HTTPS Cloudflare-protected API hostname → Python service; private object storage (Cloudflare R2) for source uploads and generated reports; Apps Script/Sheets for structured asset metadata and administrative summaries. Use short-lived signed download URLs or an authenticated report gateway for non-public reports. Never expose R2 credentials, Cloudflare API tokens, Google service credentials or signing secrets in this repository.

This repository contains no Cloudflare credentials or live R2 bucket binding. Cloudflare is therefore an integration point, not yet a deployed storage service.

## 4. Research and privacy safeguards

- Never upload identifiable respondent records or confidential facility-level material unless the client has approved the processing, lawful basis, retention and access controls.
- County/topic classification is a discovery aid, not a verified research finding. The report explicitly labels automated analysis and requires human validation.
- OCR, tables, charts, scanned annexes and low-quality PDFs can be missed. Verify every citation and numeric claim against the original source.
- The initial Python API creates a stable opaque report ID and report URLs. Review and approval workflow, full-text search, OCR, duplicate detection and role-specific access remain production hardening tasks.

## 5. Sponsored listings

The partner marketplace is visually separate from the research record. Ads must be labelled and reviewed. Business and portfolio listings should show sponsor identity. Loan listings must disclose the provider's legal name, applicable licensing, fees, APR/effective rate and repayment terms; avoid misleading guaranteed-approval claims. Political/public-affairs placements must clearly identify the sponsor and comply with Kenyan advertising/election rules and any client restrictions. Do not target ads using sensitive SRHR responses or respondent-level data. The contact links in the starter cards are placeholders and must be replaced with a monitored advertising contact before launch.

## Current deployment status

The UI and backend source files have been committed to GitHub. No Apps Script web app, Python hosting service, Cloudflare Access policy or R2 bucket has been deployed from this repository yet. Live data and document processing will remain disconnected until the endpoints are deployed and configured.
