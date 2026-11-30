# FieldInsight security and production-readiness gates

## Current release status

The GitHub Pages interface is a public demonstration workspace. The Cloudflare Worker is deployed at `https://fieldinsight-access-proxy.samterrencekabatha.workers.dev`; its Access redirect has been observed, and the server-side `ROLE_MAP` has been provisioned for three named accounts. Successful interactive sign-in and browser-based role verification are still pending. The data adapters are intentionally disconnected. Do not collect real participant, facility-confidential, payment or other sensitive data.

## Trust boundaries

- GitHub Pages serves public static files. Anything in browser JavaScript, HTML, source maps or repository history is public.
- Cloudflare Access authenticates users at the Worker hostname. The Worker validates the signed Access JWT issuer and audience, then resolves the verified email through the server-side `ROLE_MAP` secret.
- Unknown identities, missing authentication and invalid role maps fail closed. There is no default role.
- Apps Script is a separate Google identity boundary. Do not assume a Cloudflare identity proves a Google identity.
- Python handles research documents. Keep uploads, SQLite metadata and generated reports private and reachable only through a reviewed authenticated gateway.
- Do not send FGD transcripts, participant identifiers, clinical information or restricted facility records to the public GitHub Pages origin.

## Role boundaries

- `admin`: privileged oversight.
- `asset_manager`: asset read/write.
- `field_officer`: field-form catalogue preview only. No asset rows until county/assignment-level filtering exists.
- `research_assistant`: research-library/report read and form preview. No asset-register access.
- `finance`: finance-read capability only; no finance endpoint is connected.
- `viewer`: public-read only.
- Field submission endpoints are disabled for every role, including admin, until the approved submission service is built and reviewed.

## Required deployment controls

1. Enable Cloudflare Zero Trust Access, deploy the Worker and protect its hostname with an explicit approved-user/group policy.
2. Configure `ACCESS_TEAM_DOMAIN`, `ACCESS_AUD`, the exact `FRONTEND_ORIGIN`, and the Worker secret `ROLE_MAP`.
3. Configure Access CORS for the exact GitHub Pages origin. Credentialed cross-origin requests require the Access `CF_Authorization` cookie and `credentials: "include"`. Configure Access to bypass OPTIONS preflights while preserving Worker exact-origin CORS enforcement. Test third-party-cookie behaviour.
4. Do not create a broad allow policy or use shared accounts. Require MFA through the identity provider/Access policy. Review membership and revoke access promptly when assignments end.
5. Keep the Python API origin private. When a reviewed API adapter is approved, require a strong bearer token at the origin and inject it only from the Worker secret store.
6. Keep Apps Script restricted to authenticated Google Workspace users. Set an explicit `ROLE_MAP`; unassigned users must not fall back to viewer.
7. Apply county/assignment-level row filtering before giving field officers access to asset or facility records.
8. Use encrypted persistent storage, encrypted backups, tested restoration, retention/deletion schedules and access revocation.
9. Scan uploaded files, enforce request/storage quotas, rate-limit uploads and monitor failures.
10. Complete a Data Protection Impact Assessment where required, document lawful basis and controller/processor responsibilities, provide notices and obtain valid consent where appropriate under Kenya's Data Protection Act 2019 and current ODPC guidance.
11. Test access control, CORS, injection, upload abuse, audit trails, backups, deletion, accessibility and mobile workflows before go-live.

## Demo-mode rules

- Sample asset rows and county briefs are illustrative, not official county data.
- The frontend wizard keeps answers in page memory only and does not submit or persist them.
- Document selection checks file type and size in the browser; it does not upload or analyse the file.
- The Worker returns `SERVICE_NOT_CONNECTED` for data routes and `FIELD_COLLECTION_DISABLED` for field submissions.
- Synthetic `example.test` identities in unit tests are not real users and do not prove actual sign-in.
- Do not describe UI labels as proof of encryption, anonymisation, consent or authorisation.

## Incident readiness

Before launch, name a system owner and privacy contact; establish incident response, breach escalation, audit-log review, access revocation, backup recovery and documented support channels.
