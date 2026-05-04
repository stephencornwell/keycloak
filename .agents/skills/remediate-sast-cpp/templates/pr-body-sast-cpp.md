## Security: SAST Vulnerability Remediation (C/C++)

> **Reviewer note:** This PR contains C/C++ memory safety fixes. These require careful review — incorrect fixes can introduce new crashes or undefined behavior.

### Summary

This PR remediates {N} SAST findings in C/C++ code identified by Snyk Code.

### Changes

| Finding | CWE | File | Line | Fix Applied |
|---------|-----|------|------|-------------|
| {title} | {CWE-XX} | {file} | {line} | {brief fix description} |

### Fix Details

#### {Finding Title 1}
- **Vulnerability:** {what the vulnerable code did — e.g., "unbounded strcpy into fixed 256-byte buffer"}
- **Fix:** {what the fix does — e.g., "replaced with strncpy + explicit null termination, added bounds check on input length"}
- **Ownership impact:** {does this change who owns/frees memory? if so, explain}
- **ABI impact:** {does this change any function signatures or struct layouts? if so, explain}

### Regression Tests Added

| Test | What It Validates |
|------|------------------|
| `test_{name}` | {exercises the fixed code path with boundary/malicious input} |

### Validation

- [ ] Compiles with `-Wall -Wextra` — no new warnings
- [ ] All existing tests pass
- [ ] New regression tests pass
- [ ] AddressSanitizer run (if available): no errors
- [ ] Function callers reviewed for compatibility

### Compilation Output

```
{paste relevant compiler output here}
```

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {requires major refactor / unclear ownership semantics / needs architectural review} |
