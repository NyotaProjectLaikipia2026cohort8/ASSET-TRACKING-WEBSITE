# FieldInsight — SRHR Asset & Research Intelligence

FieldInsight is a public GitHub Pages interface with a separately protected identity gateway. The website remains on GitHub Pages; private services are not hosted in the public repository.

## Workspace included

- Six-view workspace: Overview, Asset Register, Field Forms, Research Library, County Intelligence and Partner Marketplace.
- Responsive design system and mobile navigation.
- Illustrative asset search/filter/CSV export.
- Four guided form previews. They validate inputs locally but do not transmit or persist submissions.
- County brief preview and local document intake checks. No document upload occurs in demo mode.
- Original legacy instruments preserved in a reference-only archive.
- Python research API with server-side bearer-token protection for protected routes.
- Apps Script starter for asset records, movements, maintenance, checkpoints and audit events.
- Cloudflare Worker identity gateway and automated role tests.

## 1. Identity and role model

The Worker validates the Cloudflare Access JWT issuer and audience, then maps the verified email to one explicitly assigned role from the server-side `ROLE_MAP` secret. There is no default role. Unknown identities, invalid role maps and missing authentication are denied.

Supported roles:

| Role | Current permissions |
|---|---|
| `admin` | Privileged oversight; all defined capability flags |
| `asset_manager` | Asset-register read/write |
| `field_officer` | Field-form catalogue preview only |
| `research_assistant` | Research-library/report read and form preview |
| `finance` | Finance-read capability (no finance service connected yet) |
| `viewer` | Public-read only |

Field officers deliberately have no access to the asset register until county/assignment-level row filtering is implemented and tested. Research assistants do not receive asset-register access. Field submissions are disabled for every role, including administrators, until the dedicated submission service and privacy controls are approved.

### Configure Cloudflare Access and Worker

1. Enable Cloudflare Zero Trust Access on the account.
2. Deploy the Worker from `cloudflare/worker/` after reviewing its source.
3. Protect the Worker hostname (the `workers.dev` hostname is supported) with an Access application and an explicit allow policy for the three named test users or an approved organisation identity group. Do not use an unrestricted `Everyone` policy.
4. Store the Access team issuer and application AUD as Worker secrets with `npx wrangler secret put ACCESS_TEAM_DOMAIN` and `npx wrangler secret put ACCESS_AUD`. Do not put either value in `wrangler.jsonc` or browser files.
5. Set `FRONTEND_ORIGIN` to the exact GitHub Pages origin, for example `https://OWNER.github.io`. An origin does not include the repository path.
6. Provision each person individually in the identity provider and assign a role in a JSON mapping stored as a Worker secret. Example only:
   ```json
   {
     "admin@example.test": "admin",
     "field.officer@example.test": "field_officer",
     "research.assistant@example.test": "research_assistant"
   }
   ```
   Store it with `npx wrangler secret put ROLE_MAP`. The `example.test` addresses are synthetic test fixtures, not real accounts. Never commit real emails or role maps to GitHub.
7. Set `AUTH_API_URL` in `assets/js/srhr-config.js` to the deployed Worker origin. The repository branch now points to `https://fieldinsight-access-proxy.samterrencekabatha.workers.dev`. This public URL is not a secret.
8. Configure Access CORS for the exact GitHub Pages origin. Cross-origin browser requests need the Access `CF_Authorization` cookie and `credentials: "include"`. Configure Access to bypass OPTIONS preflights to the Worker while preserving the Worker's exact-origin CORS checks. Confirm third-party-cookie behaviour in the target browsers.
9. Keep `API_TOKEN` unset until a reviewed data adapter is implemented. Never expose service tokens in browser JavaScript.

The Worker exposes `GET /api/session` after successful Access authentication and role resolution. It returns the authenticated email, role and capability flags with `Cache-Control: no-store`. The header in the GitHub Pages UI displays the resolved role when `AUTH_API_URL` is configured.

All data routes deliberately return `SERVICE_NOT_CONNECTED`. Field submission routes return `FIELD_COLLECTION_DISABLED` for every role. This is a safety gate, not a temporary front-end limitation.

## 2. Automated identity tests

From `cloudflare/worker/`:

```bash
npm install
npm test
node --check src/index.js
node --check src/authz.js
npx wrangler deploy --dry-run
```

The Node tests use synthetic `example.test` identities. They test role mapping and permission boundaries, not real Cloudflare login or email ownership. Real-account tests require three distinct provisioned identities, an active Access policy and browser-based verification.

## 3. Apps Script asset register

Apps Script is a separate identity boundary; Cloudflare Access authentication does not prove Google identity. Deploy the web app only for authenticated Google Workspace users, execute as the accessing user, and set Script Properties:

- `SPREADSHEET_ID`: ID of the dedicated FieldInsight spreadsheet.
- `ROLE_MAP`: JSON mapping of each approved Google account to a supported role.

Every account must have an explicit role assignment. The Apps Script asset register permits only `admin`, `asset_manager` and `finance` roles to read data; writes require `admin` or `asset_manager`. Field officers and research assistants are denied access until the asset data model supports scoped assignments. Do not use this spreadsheet for respondent names, interview answers or clinical information.

## 4. Research API

The Python FastAPI service protects report and analysis routes with a server-side `SRHR_API_TOKEN`. The current identity Worker does not forward to this service yet. Before integration, implement and test a role-aware adapter, keep the API origin private, store the matching token only in server-side secret stores, and use encrypted persistent storage with backup, retention and deletion controls. Scanned PDFs require OCR; extracted text and automated classification must be reviewed by a qualified researcher.

## 5. Production and privacy gates

- GitHub Pages is public. Anything committed to the repository or shipped to the browser is public.
- No asset records, report library, document upload or field submission service is connected to the identity gateway.
- Do not collect participant, clinical, confidential facility, payment or other sensitive data in the current preview.
- Complete a Data Protection Impact Assessment where required; document lawful basis, consent where appropriate, controller/processor responsibilities, retention and deletion.
- Add file scanning, request limits, monitoring, encrypted backups, tested recovery, incident response and access revocation.
- Commission independent security and privacy review before go-live.

See `SECURITY.md` for the release gates.
