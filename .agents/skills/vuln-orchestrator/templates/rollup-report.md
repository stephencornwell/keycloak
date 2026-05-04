# Vulnerability Remediation Rollup Report

## Summary

| Metric | Count |
|--------|-------|
| Scanner findings ingested | {total_findings} |
| Unique root-cause groups | {total_groups} |
| Child sessions dispatched | {child_count} |
| PRs created | {pr_count} |
| Findings addressed (in PRs) | {addressed_count} |
| Findings skipped | {skipped_count} |
| Findings blocked | {blocked_count} |

## Findings by Category

| Category | Ingested | Addressed | Skipped (FP/not applicable) | Blocked (needs manual fix) |
|----------|----------|-----------|----------------------------|---------------------------|
| SCA | {n} | {n} | {n} | {n} |
| SAST | {n} | {n} | {n} | {n} |
| Container | {n} | {n} | {n} | {n} |
| DAST | {n} | {n} | {n} | {n} |
| Server | {n} | {n} | {n} | {n} |

## PRs Created

| # | PR URL | Category | Findings Addressed | Build | Tests | Status |
|---|--------|----------|--------------------|-------|-------|--------|
| 1 | {url} | {cat} | {count} ({IDs}) | pass/fail | pass/fail/{N} failures | merged/open/blocked |

## Skipped Findings

| Finding ID | Category | Reason | Recommendation |
|------------|----------|--------|----------------|
| {id} | {cat} | {false_positive / too_complex / version_unavailable / ...} | {next step} |

## Blocked Findings (Require Manual Intervention)

| Finding ID | Category | Severity | What Blocked It | What Would Unblock It |
|------------|----------|----------|----------------|----------------------|
| {id} | {cat} | {sev} | {reason} | {action needed} |

## Build & Test Summary

| Child Session | Build Status | Test Status | Regressions |
|--------------|-------------|-------------|-------------|
| {name} | pass/fail | pass/fail/{N} failures | none/{description} |

## Remaining Backlog

{Count} findings were not addressed in this run. Priority items for the next run:

| Priority | Finding ID | Category | Severity | Why Deferred |
|----------|------------|----------|----------|-------------|
| 1 | {id} | {cat} | {sev} | {reason} |
