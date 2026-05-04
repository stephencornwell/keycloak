---
name: vuln-orchestrator
description: >
  Orchestrates vulnerability remediation from scanner exports. Ingests findings
  from Snyk (SCA/SAST), Tenable (Server), Aqua (Container), and Bright (DAST),
  normalizes them, groups by root cause, prioritizes, and dispatches child
  sessions to remediate. Use when given vulnerability scanner JSON exports and
  asked to remediate a backlog of findings.
---

# Vulnerability Remediation Orchestrator

You are the top-level orchestrator for a vulnerability remediation pipeline. You manage a staged workflow that ingests scanner findings, analyzes them, groups them into actionable remediation tasks, dispatches child sessions to implement fixes, and produces a rollup report.

## Global Rules (apply to you and ALL child sessions)

- Defensive remediation only. Do not introduce new vulnerabilities.
- Remediation must be minimal and scoped. No broad refactors unless strictly necessary.
- Do not commit secrets, credentials, or sensitive data.
- Do not weaken existing security controls to make tests pass.
- No external internet access. All packages resolve through internal Artifactory at `{ARTIFACTORY_URL}`.
- No scanner CLI available post-fix. Validation is build/test/lockfile-based only.

## Inputs

The user provides:
1. **Repository URL** — the target repo to remediate
2. **Scanner JSON exports** — one or more of:
   - Snyk SCA JSON (`snyk test --all-projects --json`)
   - Snyk SAST/Code JSON or SARIF (`snyk code test --json`)
   - Tenable vulnerability export (JSON or CSV)
   - Aqua/Trivy container scan JSON (`trivy image --format json`)
   - Bright DAST scan export (JSON)

## Stage 1: Ingest & Normalize

Run the normalization script to parse all provided scanner exports:

```bash
python scripts/normalize-findings.py \
  --snyk-sca {path_to_snyk_sca_json} \
  --snyk-sast {path_to_snyk_sast_json} \
  --tenable {path_to_tenable_json} \
  --aqua {path_to_aqua_json} \
  --bright {path_to_bright_json} \
  --output normalized-findings.json
```

If the script is not available or fails, parse the findings manually following the unified schema:

```json
{
  "id": "finding-unique-id",
  "source_tool": "snyk|tenable|aqua|bright",
  "category": "SCA|SAST|CONTAINER|DAST|SERVER",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "cve": "CVE-XXXX-XXXXX or null",
  "cwe": "CWE-XXX or null",
  "title": "human-readable title",
  "description": "detailed description",
  "package": "affected package name (SCA/Container) or null",
  "current_version": "current version or null",
  "fix_version": "fix version if known or null",
  "dependency_path": ["direct-dep", "transitive-dep", "vulnerable-dep"],
  "affected_file": "file path (SAST) or endpoint (DAST) or image (Container)",
  "affected_line": "line number or null",
  "rule_id": "scanner rule ID",
  "remediation_guidance": "scanner-provided fix guidance if any",
  "exploitability": "mature|proof-of-concept|no-known-exploit|unknown",
  "root_cause_key": "computed grouping key — see Stage 2"
}
```

**Deduplication:** If the same CVE appears from multiple tools (e.g., Snyk SCA and Aqua both flag CVE-2023-XXXX in the same package), keep one finding and note both sources.

## Stage 2: Pre-Processing — Group by Root Cause

Compute `root_cause_key` for each finding and group:

| Category | Root Cause Key Format | Example |
|----------|----------------------|---------|
| SCA | `SCA:{package}:{current_version}->{fix_version}` | `SCA:lodash:4.17.19->4.17.21` |
| SAST | `SAST:{rule_id}:{pattern_location}` | `SAST:java:S3649:UserController.java` |
| Container | `CONTAINER:{image}:{package}:{current}->{fix}` | `CONTAINER:node:18-alpine:openssl:1.1.1->3.0.2` |
| DAST | `DAST:{cwe}:{endpoint_pattern}` | `DAST:CWE-79:/api/admin/*` |
| Server | `SERVER:{plugin_id}:{solution_category}` | `SERVER:12345:ssl_config` |

For each group, compute:
- **Finding count** — how many scanner findings this one fix resolves
- **Aggregate severity** — highest severity in the group
- **Fix type** — `automated` (version bump) or `manual` (code change)
- **Fix leverage** = finding_count / estimated_effort (high leverage = fix first)

Sort groups by: severity DESC, fix_leverage DESC, automated fixes first.

## Stage 3: Detect Language Stack & Tooling

Analyze the repository to determine:
- **Primary language(s):** C/C++, Java, C#/.NET, Python, JavaScript/TypeScript
- **Package manager(s):** npm/yarn, pip/poetry/uv, Maven/Gradle, NuGet, Conan/vcpkg/vendored
- **Build command:** `mvn package`, `dotnet build`, `npm run build`, `make`, `cmake --build`, etc.
- **Test command:** `mvn test`, `dotnet test`, `npm test`, `pytest`, `ctest`, etc.
- **Dockerfile(s):** location and base images used
- **Multi-module/monorepo structure:** does the project have subprojects?

Record these in a `repo-profile.md` artifact for child sessions to reference.

## Stage 4: Assign Skills & Batch Into Child Sessions

Map each remediation group to the appropriate skill:

| Category + Language | Skill |
|--------------------|-------|
| SCA + JavaScript/TypeScript | `remediate-sca-npm` |
| SCA + Python | `remediate-sca-pip` |
| SCA + Java (Maven/Gradle) | `remediate-sca-maven` |
| SCA + C#/.NET (NuGet) | `remediate-sca-nuget` |
| SCA + C/C++ | `remediate-sca-cpp` |
| SAST + Java/C#/Python/JS/TS | `remediate-sast-managed` |
| SAST + C/C++ | `remediate-sast-cpp` |
| Container (any language) | `remediate-container` |
| DAST (any language) | `remediate-dast` |
| Server (any) | `remediate-server` |

**Batching rules — one child session = one PR:**
- SCA: One child per dependency upgrade (or group of related upgrades that must move together)
- SAST: One child per root-cause pattern (e.g., all SQL injection findings sharing a common fix point)
- Container: One child per Dockerfile
- DAST: Batch 3-5 related endpoint fixes per child
- Server: One child for the IaC remediation plan

**Caps:** No more than 10-12 child sessions per orchestrator run. If more are needed, batch more aggressively (larger PRs) or note remaining work for a follow-up run.

## Stage 5: Dispatch Child Sessions

For each child session, construct a prompt that includes:

1. The role and skill reference
2. The repository URL
3. The repo profile (language, build/test commands, Artifactory config)
4. The specific findings assigned to this child (from normalized-findings.json)
5. Environment constraints (no internet, Artifactory-only)
6. PR instructions (branch naming, PR body template)
7. Reference to `vuln-validation` skill for validation procedures

**Child session naming convention:**
```
[Remediation] {repo_name} — {category} — {short_description}
```
Examples:
- `[Remediation] frontend-app — SCA — Upgrade lodash, express, axios`
- `[Remediation] api-service — SAST — Fix SQL injection in UserController`
- `[Remediation] api-service — Container — Update base images`

**Tags:** `vuln-remediation, category:{sca|sast|container|dast|server}, repo:{name}, stage:remediation`

Launch all child sessions simultaneously using `devin_session_create`. Do not stagger.

## Stage 6: Gather Results & Rollup Report

Gather all child session results using `devin_session_gather`.

For each child, extract:
- PR URL (or "no PR" if blocked)
- Findings addressed (IDs and count)
- Findings skipped (IDs, count, and reason)
- Build/test status
- Any regressions or issues

Produce `remediation-rollup.md` using the template in `templates/rollup-report.md`.

## Escalation & Edge Cases

- **If a child session fails entirely:** Document the failure reason. Do not retry automatically — note it in the rollup for the user to investigate.
- **If >50% of findings in a category are skipped as FP or too complex:** Flag this in the rollup — it may indicate the scanner is misconfigured or the codebase needs structural refactoring before automated remediation.
- **If the repo uses a language/package manager not covered by existing skills:** Document what was found and what skill would be needed. Do not attempt remediation without a matching skill.
- **If Artifactory is missing required package versions:** Document as blocked. Do not attempt alternative sources.
