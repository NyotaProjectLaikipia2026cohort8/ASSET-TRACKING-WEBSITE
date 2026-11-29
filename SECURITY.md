# FieldInsight security and production-readiness gates

## Current release status
The GitHub Pages interface is a demonstration workspace. The repository contains backend starters, not a deployed production service. Do not collect real participant, facility-confidential, payment or other sensitive data until every gate below is satisfied.

## Trust boundaries
- GitHub Pages serves public static files. Anything in browser JavaScript, HTML, source maps or repository history is public.
- Apps Script is for the asset register only. It is not the respondent-data store and must not be deployed anonymously.
- Python handles research documents. Keep uploads, SQLite metadata and generated reports private and reachable only through an authenticated gateway.
- Do not send FGD transcripts, participant identifiers, clinical information or restricted facility records to the public GitHub Pages origin.

## Required deployment controls
1. Use an HTTPS API origin. Restrict direct origin access to the Cloudflare Worker, Cloudflare Tunnel or a private network.
2. Protect the Worker route with a Cloudflare Access application and explicit user/group policy. Configure the Access audience (ACCESS_AUD).
3. The Worker verifies the Cloudflare Access JWT and injects API_TOKEN server-side. Never put API_TOKEN in public JavaScript.
4. Set FRONTEND_ORIGIN to the exact GitHub Pages origin. Do not use wildcard CORS.
5. Set SRHR_API_TOKEN on the Python service to the same strong random value stored as the Worker secret API_TOKEN. The API fails closed if the token is absent.
6. Use a persistent encrypted volume for SRHR_DATA_DIR; configure encrypted backups, tested restoration and retention/deletion procedures.
7. Scan uploaded files for malware, enforce request and storage quotas, rate-limit uploads, and monitor failures. The 20 MB application limit is not a substitute for infrastructure limits.
8. Configure Apps Script Script Properties: SPREADSHEET_ID, ALLOWED_EMAILS and ROLE_MAP. Restrict the web app to authenticated Google accounts in the approved Workspace. Test identity resolution with every intended account.
9. ROLE_MAP is JSON mapping lowercase email addresses to admin, asset_manager, viewer or finance. ALLOWED_EMAILS is a legacy allowlist; accounts not in ROLE_MAP receive viewer. Give write roles only to approved asset custodians.
10. Create a separate approved submission service for budget, facility, FGD and payment instruments. The existing Apps Script asset API does not implement these submissions. Apply a documented role matrix, consent workflow, retention, audit and field-level access rules before enabling those forms.
11. Complete a Data Protection Impact Assessment where required, document lawful basis and controller/processor responsibilities, provide notices, and obtain valid consent where consent is the appropriate basis. Apply Kenya's Data Protection Act 2019 and current ODPC guidance.
12. Test access control, cross-origin behaviour, injection, upload abuse, backups, deletion, audit trails, accessibility and mobile workflows before go-live.

## Demo-mode rules
- Sample asset rows and county briefs are illustrative, not official county data.
- The frontend wizard keeps answers in page memory only and does not submit or persist them.
- Document selection checks file type and size in the browser; it does not upload or analyse the file.
- Never describe a badge as proof of encryption, anonymisation, consent or authorization. Those claims require backend enforcement and evidence.

## Incident readiness
Before launch, name a system owner and privacy contact; establish incident response, breach escalation, audit-log review, access revocation, backup recovery and documented support channels. Do not publish real reports until a human reviewer approves each output and its disclosure level.
