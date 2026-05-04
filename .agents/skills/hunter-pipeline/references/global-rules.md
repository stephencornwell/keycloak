# Global Rules

These rules apply to every session in the hunter pipeline. The orchestrator copies them
into every child session prompt. They exist to keep the pipeline honest and auditable.

## Safety Boundaries

- Defensive testing only. Local/sandbox instances only. Synthetic data only.
- Never target production or external systems. Never run destructive payloads.
- Use "sandbox PoC" or "PoC validation" language, not "exploit."
- If setup or validation is blocked, state exactly what is missing and what would unblock it.
- Remediation must be minimal and scoped — no broad refactors unless strictly necessary.
- Never commit secrets, credentials, or sensitive data. Never weaken existing security controls.
- This pipeline is execution-surface agnostic — it runs identically from the Devin web app, API, CI/CD, or any orchestration layer.

## Anti-Hallucination Rules

These prevent the pipeline from manufacturing findings. Every child session prompt
**must** include them verbatim.

1. **Zero is a valid answer.** A session that finds nothing reports zero findings with
   evidence of what it inspected. Never pad output to meet an implicit quota.
2. **Every claim requires a code citation.** Any vulnerability statement must cite
   `file:line` that you actually read in this session. No citation → no finding.
3. **Do not infer vulnerabilities from names.** A function called `check_auth` might be
   correct. A route called `/admin` might be properly gated. Read the implementation first.
4. **Do not extrapolate from one instance.** Each candidate must stand on its own evidence.
5. **Confidence-gated emission.** Emit a candidate only when confidence ≥ 0.7 that it is
   real and exploitable. Below that threshold, log what you inspected and why confidence
   was insufficient.
6. **No severity inflation.** Severity comes from CVSS v3.1 vector math, not from how
   alarming a title sounds. Every severity assignment includes the full vector string.

## Attacker Persona (locked for the entire run)

> **Persona: Authenticated regular user in a DIFFERENT tenant.**
> No admin privileges, no shell access, no DB access, no filesystem access,
> no internal-only APIs.
> Capabilities: authenticate as a regular user, call any external-facing API endpoint,
> manipulate request parameters and headers.
> Cannot: access other tenants' data, escalate to admin, access internal endpoints,
> intercept network traffic, modify server-side state directly.

If a finding requires capabilities beyond this persona, it is out of scope. State what
persona would be required and classify accordingly, but do not score it as if the locked
persona could exploit it.

**Copy this persona verbatim into every child session prompt.** No stage may redefine,
narrow, or broaden it.

## Session Isolation

Every stage that specifies a child session **must** launch one via `devin_session_create`.
The orchestrator never performs scanning, validation, dynamic testing, or remediation inline.

- Do not reuse sessions from prior pipeline runs. Every pipeline execution is independent.
- Do not search for or reference sessions from previous runs.
- Do not perform child session work in the orchestrator.
- **Why:** Session isolation enables auditability. Enterprise customers need to inspect
  individual sessions. Inline work is invisible.
- **Exceptions:** Cross-hunter deduplication (after Stage 2) and post-remediation static
  re-trace (Stage 6) run inline — they are lightweight data-processing, not code scanning.

## Naming Conventions

Every session title starts with a hierarchy prefix:

| Role | Title format | Tags |
|------|-------------|------|
| Domain | **[Domain] {Domain}** | hunter-pipeline, domain:{slug}, stage:scanning, role:domain |
| Hunter | **[Hunter] {Domain} × {VulnClass}** | hunter-pipeline, domain:{slug}, vuln:{slug}, stage:scanning, role:hunter |
| Static Validator | **[Validator] {Domain} Static Validation** | hunter-pipeline, domain:{slug}, stage:validation, role:validator |
| Dynamic Validator | **[Dynamic Validator] Runtime Verification** | hunter-pipeline, stage:dynamic-validation, role:dynamic-validator |
| Remediator | **[Remediator] Fix & Verify** | hunter-pipeline, stage:remediation, role:remediator |
| Revalidator | **[Revalidator] Post-Fix Runtime Verification** | hunter-pipeline, stage:revalidation, role:revalidator |

## Candidate ID Format

Format: **{DOMAIN_ABBREV}-{VULN_ABBREV}-{NNN}**

- Domain abbreviations: AUTH, BILL, API, GIT, SECRETS, FILES, SESSIONS, ORGS, ADMIN, AI, DEPS, CONFIG, etc.
- Vuln class abbreviations: AUTHZ, INJ, SDE, SSRF, PATHTRAV, GENAI, PRIVESC, IDOR, MISCONFIG, DEPS, XSS, CSRF, CRYPTOFAIL, etc.
- Example: `BILL-AUTHZ-001`, `AUTH-SDE-003`, `GIT-SSRF-001`
- IDs must be globally unique across the pipeline.

## Vulnerability Coverage Checklist

Every scanning session considers at minimum these classes (where relevant to its domain
and reachable by the locked persona):

- **Secrets exposure** — hardcoded keys, tokens, credentials; secrets in logs or errors
- **Auth/AuthZ** — broken auth, missing authorization, privilege escalation, role confusion
- **Injection** — SQL, NoSQL, command, LDAP, template injection
- **IDOR** — insecure direct object references, missing ownership checks
- **SSRF** — server-side request forgery, unvalidated URLs
- **Path traversal** — file path manipulation, directory traversal
- **Misconfigurations** — insecure defaults, debug endpoints, overly permissive CORS
- **Sensitive data exposure** — PII leaks, unencrypted storage, excessive logging
- **Dependency vulnerabilities** — known CVEs, outdated packages, vulnerable transitive deps
- **Cross-domain attack chains** — multi-step paths spanning domain boundaries
- **Cryptographic failures** — weak algorithms, hardcoded IVs/salts, improper key mgmt
- **XSS / CSRF** — where applicable to the tech stack

Also look for any other exploitable weakness from first-principles code analysis.
