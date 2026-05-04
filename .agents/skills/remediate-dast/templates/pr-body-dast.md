## Security: DAST Vulnerability Remediation

### Summary

This PR remediates {N} DAST findings ({vulnerability types}) identified by Bright scanning on {endpoint pattern(s)}.

### Changes

| Endpoint | Method | CWE | Vulnerability | File | Fix Applied |
|----------|--------|-----|--------------|------|-------------|
| {endpoint} | {GET/POST/...} | {CWE-XX} | {type} | {handler file} | {brief fix description} |

### Fix Details

#### {Endpoint 1}
- **Bright finding:** {method} {endpoint} — {vulnerability type}
- **Handler location:** {file}:{line}
- **Vulnerable input flow:** {parameter/header/body field} → {how it reaches the sink}
- **Fix:** {what the fix does}
- **Exploit payload from Bright:** `{payload}` — this input is now properly handled

### Regression Tests Added

| Test | What It Validates |
|------|------------------|
| `test_{name}` | Sends {malicious payload} to {endpoint}, asserts response is {safe behavior} |

### Validation

- [ ] Build succeeds
- [ ] All existing tests pass
- [ ] New regression tests pass
- [ ] (If app runs locally) Replayed exploit request — response is safe

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Endpoint | Reason |
|------------|----------|--------|
| {id} | {endpoint} | {could not locate handler / requires architectural change / ...} |
