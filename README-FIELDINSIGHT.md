# FieldInsight — SRHR Asset & Research Intelligence

This upgrade is additive. The original SRHR toolkit and its interview/facility-assessment content remain in `index.html`; the new workspace is inserted at the top. It provides a premium dashboard, asset register preview, research upload interface, county report discovery and clearly separated sponsored placements.

## What is implemented in this repository

- Enterprise workspace shell in `index.html`, styled by `assets/css/fieldinsight-enterprise.css`.
- Workspace navigation, mobile drawer, sample asset filtering/CSV export, guided four-form preview, county brief preview and local document intake checks in `assets/js/fieldinsight-enterprise.js`.
- The previous SRHR workspace scripts and styles remain in the repository for reference; the new landing page does not load the legacy template scripts.
- Public endpoint placeholders in `assets/js/srhr-config.js` (no secrets belong here).
- Python FastAPI service in `research-api/`: PDF/DOCX/TXT text extraction, county/theme classification, indexed report metadata, HTML evidence briefs and downloadable text-based PDFs.
- Apps Script starter backend in `apps-script/Code.gs`: assets, movements, maintenance, checkpoints and audit log sheets with Google-account allowlisting.

## 1. Google Sheets + Apps Script

1. Create a dedicated Google Spreadsheet for this project; do not reuse the unrelated payroll spreadsheet.
2. Open Extensions → Apps Script and paste `apps-script/Code.gs` into `Code.gs`.
3. In Project Settings → Script Properties, add:
   - `SPREADSHEET_ID`: the ID of the dedicated spreadsheet.
   - `ALLOWED_EMAILS`: comma-separated approved Google accounts (legacy allowlist; accounts default to viewer).
   - `ROLE_MAP`: JSON mapping lowercase email addresses to roles, for example `{"admin@example.org":"admin","asset.manager@example.org":"asset_manager","auditor@example.org":"viewer","finance@example.org":"finance"}`. Supported roles are `admin`, `asset_manager`, `viewer` and `finance`. Field visibility is minimised by role: viewers do not receive custodian, serial number or purchase cost; asset managers receive custodian and serial number but not purchase cost; finance receives purchase cost but not custodian or serial number; admins receive all asset fields.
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

Set deployment environment variables from `.env.example`. Use a persistent volume for `SRHR_DATA_DIR`; ephemeral serverless filesystems will lose uploaded documents and the SQLite index. Configure `SRHR_ALLOWED_ORIGINS` to the exact deployed website origin and `PUBLIC_API_URL` to the public Cloudflare Worker API hostname (not the private Python origin). Then set `PYTHON_API_URL` in `assets/js/srhr-config.js`.

The API now fails closed when `SRHR_API_TOKEN` is missing and requires the bearer token for analysis, report-index and report-download routes. Do not put a bearer token in public JavaScript. A Cloudflare Worker proxy starter is provided in `cloudflare/worker/`; it verifies the Cloudflare Access JWT and injects the API token server-side. Deploy the Worker behind a Cloudflare Access application, restrict the API origin to the Worker/private network, and follow `SECURITY.md`. Keep upload storage private; publish only reviewed report outputs. Configure rate limits, file scanning, backups and retention before production.

## 3. Cloudflare deployment pattern

Recommended production path: browser → HTTPS Cloudflare-protected API hostname → Python service; private object storage (Cloudflare R2) for source uploads and generated reports; Apps Script/Sheets for structured asset metadata and administrative summaries. Use short-lived signed download URLs or an authenticated report gateway for non-public reports. Never expose R2 credentials, Cloudflare API tokens, Google service credentials or signing secrets in this repository.

This repository contains no Cloudflare credentials or live R2 bucket binding. Cloudflare is therefore an integration point, not yet a deployed storage service.

## 3A. Cloudflare Access Worker proxy

The Worker source is in `cloudflare/worker/`. It uses Wrangler JSONC configuration, Cloudflare Access JWT verification, server-side API token injection, exact-origin CORS, streaming request/response forwarding, and structured error logs.

1. Create a Cloudflare Access self-hosted application for the Worker API hostname and define the allowed users/groups.
2. Copy the Access team domain and application audience into `cloudflare/worker/wrangler.jsonc`. Set `API_ORIGIN` to the private HTTPS Python service origin, `FRONTEND_ORIGIN` to the exact site origin, and optionally `ALLOWED_EMAILS`.
3. From `cloudflare/worker/`, run `npm install`.
4. Set the API token as a Worker secret: `npx wrangler secret put API_TOKEN`. Set the same random value as `SRHR_API_TOKEN` in the Python service environment. Do not commit either value.
5. Run `npx wrangler deploy --dry-run`, then deploy with `npx wrangler deploy` after review.
6. Restrict the Python origin so it cannot be reached directly from the public internet; allow the Worker/private tunnel path only. Keep the Access application and API hostname under a domain you control.

The Worker verifies the Access JWT and then adds the private bearer token. The browser must never receive the bearer token. The current FieldInsight UI is not yet wired to call this proxy; frontend integration must use the Access session and credentialed CORS after the hostname/domain setup is confirmed.

## 4. Research and privacy safeguards

- Never upload identifiable respondent records or confidential facility-level material unless the client has approved the processing, lawful basis, retention and access controls.
- County/topic classification is a discovery aid, not a verified research finding. The report explicitly labels automated analysis and requires human validation.
- OCR, tables, charts, scanned annexes and low-quality PDFs can be missed. Verify every citation and numeric claim against the original source.
- The initial Python API creates a stable opaque report ID and report URLs. Review and approval workflow, full-text search, OCR, duplicate detection and role-specific access remain production hardening tasks.

## 5. Sponsored listings

The partner marketplace is visually separate from the research record. Ads must be labelled and reviewed. Business and portfolio listings should show sponsor identity. Loan listings must disclose the provider's legal name, applicable licensing, fees, APR/effective rate and repayment terms; avoid misleading guaranteed-approval claims. Political/public-affairs placements must clearly identify the sponsor and comply with Kenyan advertising/election rules and any client restrictions. Do not target ads using sensitive SRHR responses or respondent-level data. The contact links in the starter cards are placeholders and must be replaced with a monitored advertising contact before launch.

## Current deployment status

The UI and backend source files have been committed to GitHub. No Apps Script web app, Python hosting service, Cloudflare Access policy or R2 bucket has been deployed from this repository yet. Live data and document processing will remain disconnected until the endpoints are deployed and configured.


## Enterprise workspace release

The branch `upgrade/fieldinsight-production-workspace` contains the redesigned six-view landing workspace, responsive design system, guided demonstration forms, asset filtering/export, county preview, private research API authentication hardening, and a Cloudflare Access Worker proxy starter. The frontend deliberately labels all records and previews as demonstration-only. It does not yet submit field forms or connect the new UI to live asset records.

Before release, review `SECURITY.md`. The four field instruments need a separately approved, authenticated submission API and migration of the complete legacy question banks. Do not deploy the current form previews for real field collection.
