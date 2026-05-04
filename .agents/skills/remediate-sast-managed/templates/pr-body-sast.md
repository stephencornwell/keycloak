## Security: SAST Vulnerability Remediation

### Summary

This PR remediates {N} SAST findings ({vulnerability types}) identified by Snyk Code.

### Changes

| Finding | CWE | File | Line | Fix Applied |
|---------|-----|------|------|-------------|
| {title} | {CWE-XX} | {file} | {line} | {brief fix description} |

### Fix Details

#### {Finding Title 1}
- **Vulnerability:** {what the vulnerable code did}
- **Fix:** {what the fix does and why it's safe}
- **Data flow:** {source} → {intermediate steps} → {sink} (now blocked at {point})

### Regression Tests Added

| Test | What It Validates |
|------|------------------|
| `test_{name}` | {sends malicious input X, asserts it is sanitized/rejected} |

### Validation

- [ ] Build succeeds
- [ ] All existing tests pass
- [ ] New regression tests pass
- [ ] Code path manually traced: tainted data no longer reaches sink unsanitized

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {too complex / requires architectural change / false positive} |
