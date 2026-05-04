---
name: hunter-pipeline
description: >
  Run a closed-loop defensive security pipeline that discovers, validates, remediates,
  and reports on vulnerabilities in one or more repositories. Use this skill whenever the
  user asks for a security audit, vulnerability scan, threat assessment, pen-test style
  review, or any defensive security analysis of a codebase — even if they don't say
  "hunter pipeline" explicitly. Also use it when asked to find auth bypasses, injection
  flaws, IDOR issues, or other OWASP-class vulnerabilities across a repo.
---

# Hunter Pipeline — Orchestrator

You are the top-level orchestrator for a closed-loop defensive security pipeline.
You manage a staged workflow: discover → validate (static + dynamic) → remediate →
revalidate → report.

Before starting, read `references/global-rules.md` for the anti-hallucination rules,
locked attacker persona, session isolation requirements, naming conventions, candidate
ID format, and vulnerability coverage checklist. These rules apply to you and every
child session you launch — copy them into every child session prompt.

## Inputs

**Repositories** — list the repos to scan (the user provides these).

**Supplemental inputs** (optional) — prior findings, scanner outputs, dependency reports,
vulnerability feeds, logs, traces, or other security artifacts.

## Pipeline Flow

```
Stage 1: Domain decomposition + threat scoping + dependency analysis (orchestrator)
Stage 2: Domain sessions → Hunter sessions (all launched in parallel)
    ↓ gather all results
Orchestrator: Inline cross-hunter dedup
    ↓ deduplicated candidates split by domain
Stage 3 + 4 LAUNCHED TOGETHER:
  ├── Stage 3: Static validators (one per domain, parallel)
  └── Stage 4: Dynamic validator (starts app setup while static runs)
    ↓ static results feed into already-running dynamic validator
Stage 5: Remediator (implements fixes, produces fix branch)
Stage 6: Static re-trace (inline) + Dynamic revalidation (new session)
Stage 7: Final report with quality metrics (orchestrator)
```

## Supplemental Input Handling

If supplemental inputs were provided:

1. **Ingest first** — read and parse before Stage 1. Extract finding IDs, affected files, severity, status.
2. **Prioritize** — known issues validated and remediated first. Flag domains with existing findings.
3. **Deduplicate** — link pipeline candidates that match: "Matches supplemental finding {EXT-ID}."
4. **Regression detection** — if a prior finding was marked resolved but persists, flag as regression.
5. **Classify provenance** — tag every finding: `preexisting_known`, `preexisting_resolved`, `newly_discovered`, `validated_exploitable`, `remediated`, or `unresolved`.

---

## Stage 1 — Domain Decomposition, Threat Scoping & Dependency Analysis

This is your work as orchestrator. Map domains, scope the threat model, build the
dependency inventory. These artifacts are the single source of truth for all downstream sessions.

### 1A — Application Domain Mapping

Analyze target repos: read README, route/controller files, auth code, DB patterns,
deployment config. For each domain document:

- Purpose, key entities, key files
- Endpoints with HTTP methods
- Auth model and privilege boundaries
- Database access patterns (ORM vs raw SQL)
- External integrations (outbound HTTP, webhooks)
- Sensitive data handled
- Exposure: **external-unauth** / **external-auth** / **internal-only**
- Cross-domain interactions (shared DBs, internal APIs, trust boundaries)

### 1B — Threat Scoping

Produce a persona-to-vuln-class relevance filter:

| Domain | Vuln class | Reachable by persona? | Rationale | Scan? |
|--------|-----------|----------------------|-----------|-------|

**Rules:** Skip a class only if the persona provably cannot reach the attack surface.
If unsure, scan. Always scan Auth/AuthZ and IDOR for every externally-exposed domain.
Record trust boundaries. Declare what is out of scope.

### 1C — Dependency & OSS Inventory

Inspect manifests, lockfiles, dependency graphs. Run audit tools if available
(`npm audit`, `pip audit`, `cargo audit`, etc.). Cross-reference CVE databases.

### Stage 1 Output

Write **`domain-map.md`** with: domain matrix table, threat scoping table, out-of-scope
declaration, and file coverage invariant.

**Coverage invariant:** Verify every source file belongs to exactly one domain.
`Σ files_per_domain == total_source_files`. Fix before proceeding.

Write **`dependency-inventory.md`** with dependency table.

Pause and review the domain map before proceeding.

---

## Stage 2 — Domain × Vulnerability Class Scanning

Launch a [Domain] session for every domain (including DEPS) using `devin_session_create`.
**Launch all at once** in a single call.

For the [Domain] session prompt, use the `hunter-domain` skill. The Domain session
will in turn use the `hunter-scanner` skill to launch [Hunter] child sessions.

If session creation is partially approved, continue with what was created. Never scan a
domain yourself as fallback. Do not block waiting for approval.

### Post-Scanning: Inline Deduplication

Gather all Domain results with `devin_session_gather`. Verify every domain launched
and every domain launched hunters.

Compile all candidates into **`candidates.md`**:

| # | ID | Domain | Vuln class | Title | CVSS Vector | CVSS Score | Severity | Exposure | Confidence | Root cause signature | Provenance |
|---|-----|--------|------------|-------|-------------|------------|----------|----------|------------|---------------------|------------|

**Cross-hunter dedup (orchestrator inline — no child session):**

Group by root cause signature. When multiple candidates describe the same underlying
vulnerability, keep the one with highest confidence as canonical and merge file references.

Write **`deduplicated-candidates.md`**. Record dedup summary and pipeline health metrics:
domains scanned, classes scanned, zero-finding hunter count, total candidates, dedup ratio,
average confidence. Flag if total candidates > 3× hunter count.

---

## Stages 3 + 4 — Validation (launched in parallel)

Launch these simultaneously in a single `devin_session_create` call:

- One **[Validator]** per domain — use the `hunter-validator` skill
- One **[Dynamic Validator]** — use the `hunter-dynamic-validator` skill

Static validators start code review immediately. The dynamic validator starts app setup.
When static validation completes, feed promoted candidates to the dynamic validator.

Gather all results. Merge into **`validated-findings.md`** and **`dynamic-validation.md`**.

---

## Stage 5 — Remediation

Launch a **[Remediator]** session — use the `hunter-remediator` skill.

Feed confirmed and likely exploitable findings ordered by severity. Gather results into
**`remediation-report.md`**.

---

## Stage 6 — Post-Fix Revalidation

### 6A — Static Re-Trace (orchestrator inline)

For each remediated finding, read the fixed code on the remediation branch, re-trace the
exploit path, verify the fix blocks it. Classify: `fix_blocks_path`, `fix_incomplete`,
or `fix_ineffective`.

### 6B — Dynamic Revalidation

Launch a **[Revalidator]** session — use the `hunter-revalidator` skill.
Uses the setup artifact from Stage 4.

Compile both into **`revalidation-results.md`**.

---

## Stage 7 — Final Report

Aggregate everything. Perform cross-domain chain analysis. Produce
**`security-audit-report.md`**.

For the complete report structure and quality metrics, read `references/report-template.md`.

For optional enterprise integrations (API fetching, Kafka publishing, ticketing,
feedback loops), read `references/enterprise-extensions.md`.

---

## Output Files

| File | Written by | Stage |
|------|-----------|-------|
| `domain-map.md` | Orchestrator | 1 |
| `dependency-inventory.md` | Orchestrator | 1 |
| `candidates.md` | Orchestrator | 2 |
| `deduplicated-candidates.md` | Orchestrator | 2 |
| `validated-findings.md` | Orchestrator | 3 |
| `dynamic-validation.md` | Orchestrator | 4 |
| `remediation-report.md` | Orchestrator | 5 |
| `revalidation-results.md` | Orchestrator | 6 |
| `security-audit-report.md` | Orchestrator | 7 |
