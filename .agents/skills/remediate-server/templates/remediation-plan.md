# Server Vulnerability Remediation Plan

This plan covers server/infrastructure findings that cannot be remediated in application code. These require action by the infrastructure or operations team.

## Summary

| Priority | Count | Category |
|----------|-------|----------|
| Critical | {n} | {category} |
| High | {n} | {category} |
| Medium | {n} | {category} |
| Low | {n} | {category} |

## Critical / High Priority Items

### {Finding Title}
- **Tenable Plugin ID:** {id}
- **CVE:** {CVE-ID}
- **Severity:** {severity}
- **Affected Host(s):** {hostname / IP}
- **Description:** {what Tenable found}
- **Recommended Action:**
  1. {specific step 1 — e.g., "Update OpenSSH to version 9.3p2 or later"}
  2. {specific step 2 — e.g., "Apply OS security patches: apt update && apt upgrade"}
  3. {specific step 3 — e.g., "Restart the SSH service: systemctl restart sshd"}
- **Verification:** {how to confirm the fix — e.g., "Run: ssh -V and confirm version >= 9.3p2"}
- **Risk if deferred:** {what could happen if this isn't fixed}

## Medium / Low Priority Items

| Plugin ID | CVE | Severity | Host | Finding | Recommended Action |
|-----------|-----|----------|------|---------|-------------------|
| {id} | {CVE} | {sev} | {host} | {title} | {action} |

## Items Fixed in Code (for reference)

These items were addressed in the accompanying PR and do not require infrastructure action:

| Finding | Fix | PR |
|---------|-----|-----|
| {title} | {what was changed in IaC/config} | {PR URL} |

## Recommended Patch Schedule

| Priority | Timeline |
|----------|----------|
| Critical | Within 48 hours |
| High | Within 1 week |
| Medium | Within 30 days |
| Low | Next maintenance window |
