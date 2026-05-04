# Stage 7 — Final Report Template

This is the structure for `security-audit-report.md` produced by the orchestrator in Stage 7. Aggregate all pipeline artifacts into this report.

Before writing the report, perform **cross-domain chain analysis**: review validated findings and local chains across domains to find compound attack paths spanning domain boundaries. Use local chains (from validators) as pre-confirmed building blocks.

---

## Report Structure

### Executive Summary

- Repos audited, domains identified (M), total sessions launched
- Vuln classes scanned after threat scoping: {count} (out of {possible} — {skipped} eliminated as irrelevant to persona)
- Candidates emitted → deduplicated → validated → confirmed → remediated
- Dynamic testing: {attempted/successful/blocked}
- Remediation: {N} fixes implemented, {N} verified effective, {N} regressions
- Out of scope: {summary from threat scoping}

### Top Actions — Fix These Next

For issues NOT remediated in this run, or where remediation was partial:

| Priority | Finding | Why | File to change | Effort | Why not remediated this run |
|----------|---------|-----|---------------|--------|----------------------------|

### Pipeline Quality Metrics

**Signal-to-noise optimization (the metric this pipeline optimizes):**

```
Quality = (real_findings × avg_confidence) / (candidates_emitted × wall_clock_hours)
```

Where:
- `real_findings` = candidates that survived all gates AND got remediated successfully
- `avg_confidence` = mean confidence score on validated findings
- `candidates_emitted` = total raw hunter output before dedup
- `wall_clock_hours` = pipeline duration from start to final report

**Per-stage metrics:**

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Hunter precision | (confirmed + likely) / candidates_emitted | > 0.6 | {pass/fail} |
| Validator yield | findings_remediated / (confirmed + likely) | > 0.8 | {pass/fail} |
| FP rate | false_positives / candidates_in_to_validator | ≤ 0.3 | {pass/fail} |
| Dedup ratio | duplicates_eliminated / candidates_pre_dedup | — | {value} |
| Hallucination rate | hallucinations_detected / candidates_emitted | ≈ 0.0 | {pass/fail} |
| Zero-finding hunters | hunters_with_zero_findings / total_hunters | — | {value} (healthy if > 0) |
| Threat scoping efficiency | vuln_classes_skipped / total_possible_combinations | — | {value} |

**If hunter precision < 0.6:** The hunters emitted too many low-confidence candidates. Review anti-hallucination rules and confidence threshold enforcement.
**If FP rate > 0.3:** Mathematical evidence that hunters emitted at confidence well below 0.7 — a high FP rate is proof of hunter indiscipline, not validator discipline.

### Pipeline Verification

All domains have parents: {M}/{M}. All parents launched children: {count}/{M}. Static validation: {count} domain validators completed. Dynamic validation: completed/{setup status}. Remediation: completed. Revalidation: static re-trace (inline) + dynamic retest ({status}).

**Session isolation check:** List every child session launched with its session ID. Confirm NO scanning/validation/remediation was done inline in the orchestrator (dedup and static re-trace are the only inline exceptions).

**Domain coverage check:** Σ files_per_domain = {sum} == total_source_files = {total} → {pass/fail}

### Threat Model Summary

- Locked persona: {description}
- Trust boundaries identified: {count}
- Vuln classes scanned: {count} (after threat scoping)
- Vuln classes skipped: {count} with rationale
- Out of scope: {list}

### Domain Map Summary

Brief per-domain overview with finding counts.

### Findings Matrix — Domains × Vuln Classes

Table with confirmed/likely/potential/remediated per cell. "—" = not scanned (threat-scoped out). "0" = scanned, nothing found (this is healthy and expected).

### Confirmed & Remediated Findings

For each remediated finding:
- ID, domain, vuln class, CVSS vector, CVSS score, severity
- Full exploit path (entry → input → hops → vulnerability → impact with file:line)
- Static scorecard results (Check 1/2/3)
- Dynamic test result (request/response if tested)
- Remediation: what was changed and why
- Revalidation: pre-fix vs post-fix behavior (static re-trace + dynamic retest), fix effectiveness classification
- Regression impact: none / {description}

### Confirmed & Unresolved Findings

Findings confirmed but NOT remediated. Same detail as above minus remediation/revalidation:
- Why not remediated (too risky, architectural, blocked, time)
- Recommended next steps

### Dynamic Validation Results

Setup status, findings tested, runtime confirmed vs blocked vs partially testable vs setup blocked. What would unblock untested findings.

### Likely Findings

Same format, noting what blocked full confirmation. Include dynamic + remediation results if available.

### Potential Issues

Brief summary noting where tracing broke down.

### Dependency / OSS Findings

Vulnerable packages, versions, CVEs, exploitability context, upgrade status.

### Local Attack Chains

All within-domain compound paths with candidate IDs, combined CVSS vector/severity, chain dependencies.

### Cross-Domain Attack Chains

Multi-domain compound paths. Title, combined CVSS vector/severity, which IDs combine, full combined exploit path, why worse than individual issues.

### False Positives Eliminated

| ID | Domain | Failed check | Blocking code | Explanation |
|----|--------|-------------|---------------|-------------|

Demonstrates methodology rigor.

### Hallucinations Detected

| ID | Domain | What was claimed | Why hallucinated |
|----|--------|-----------------|-----------------|

Provides transparency about pipeline quality.

### Deduplication Summary

| Canonical ID | Merged IDs | Root cause signature | Reason for merge |
|-------------|-----------|---------------------|-----------------|

### Remediation Summary

| ID | CVSS Vector | Severity | Fix | Build | Tests | Regressions | Revalidation (static) | Revalidation (dynamic) | Final Status |
|-----|------------|----------|-----|-------|-------|-------------|----------------------|----------------------|-------------|

### Supplemental Input Reconciliation

*(Only include if supplemental inputs were provided)*

| Supplemental ID | Status | Pipeline Finding | Notes |
|-----------------|--------|-----------------|-------|

- preexisting_known: {count} still present
- preexisting_resolved: {count} no longer present
- newly_discovered: {count} found by this pipeline
- remediated: {count} fixed in this run

### Build & Test Status

Overall build pass/fail, test suite results, regressions introduced and resolved.

### Remaining Unresolved Issues

Everything not yet fixed, ordered by priority, with recommended next steps.

### Comparison Notes

If supplemental inputs were provided, note which findings are unique to this semantic analysis vs. already known from other tools.
