---
name: vuln-validation
description: >
  Cross-cutting validation procedures for vulnerability remediation. Provides
  a consistent validation checklist across all vulnerability types. Invoked
  by other remediation skills after implementing fixes. Covers build validation,
  test execution, regression test writing, and fix verification without
  scanner CLI access.
---

# Vulnerability Remediation Validation

This skill provides the standard validation procedures used across all remediation types. It is invoked by the category-specific remediation skills after a fix has been implemented.

## Environment Constraints

- **No external internet access.**
- **No scanner CLI available.** Cannot re-run Snyk, Tenable, Aqua, or Bright to verify the fix.
- **Test coverage varies.** Some repos have <50% coverage. The agent must add coverage for the fix.

## Validation Checklist

Every remediation PR must pass ALL applicable gates before submission:

### Gate 1: Build (HARD GATE)

The project must compile/build successfully after the fix.

- **Compiled languages (C/C++, Java, C#):** Compilation must succeed with zero errors. Note any new warnings.
- **Interpreted languages (Python, JS/TS):** Import/syntax checks must pass. For TypeScript, `tsc` must succeed.
- **Dockerfiles:** `docker build` must succeed (Container fixes).

**If the build fails:** The fix is incorrect. Do NOT create a PR. Debug and fix, or document as blocked.

### Gate 2: Existing Tests (HARD GATE)

All pre-existing tests must pass.

Run the project's test command:
- `npm test`, `yarn test`
- `pytest`, `python -m pytest`
- `mvn test`, `gradle test`
- `dotnet test`
- `ctest`, `make test`
- Or whatever is defined in the project's CI configuration

**If tests fail:**
1. Determine if the failure is **pre-existing** (also fails on the main branch without your changes) or **caused by your fix**
2. To check: `git stash`, run tests, `git stash pop` — if they fail without your changes too, they're pre-existing
3. Pre-existing failures: document in the PR body ("N tests were already failing before this change") and proceed
4. Fix-caused failures: the fix broke something. Either:
   - Fix the regression (preferred)
   - If the test was testing the insecure behavior (rare but possible): update the test AND explain why in the PR
   - If the regression is complex: document as blocked

### Gate 3: Regression Test (STRONG RECOMMENDATION)

Write at least one test that validates the fix prevents the vulnerability.

**For SCA fixes:**
- A regression test is usually not necessary for a version bump
- If the upgrade changed behavior: test the new behavior
- For major version upgrades with API changes: test the migrated code paths

**For SAST fixes:**
- Write a test that sends malicious input through the previously-vulnerable code path
- Assert the input is sanitized, rejected, or encoded
- Example: SQL injection fix → test that `'; DROP TABLE users; --` in a parameter doesn't alter query behavior
- Example: XSS fix → test that `<script>alert(1)</script>` in a field is HTML-encoded in the response

**For Container fixes:**
- Regression test = Docker build succeeds (covered in Gate 1)
- If the app can run in the container: a smoke test (health check endpoint responds)

**For DAST fixes:**
- Write an HTTP-level test that replays the exploit:
  - Send the malicious request payload from the Bright finding
  - Assert the response is safe (no reflected payload, proper status code, security headers present)
- Use the project's existing HTTP test framework

**For Server/IaC fixes:**
- `terraform validate`, `kubectl --dry-run`, `nginx -t` as applicable

### Gate 4: Fix Verification (NO SCANNER)

Since we cannot re-run scanners, verify the fix through alternative means:

**SCA:**
1. Search the lockfile for the vulnerable version string — must NOT appear
2. Check the dependency manifest: the version constraint must allow only fixed versions
3. For transitive deps: verify the override is in the correct location (parent POM, root package.json, etc.)

**SAST:**
1. Manually trace the data flow from source to sink
2. Confirm the tainted input can no longer reach the dangerous function unsanitized
3. Verify the fix follows the project's existing patterns (don't introduce a new sanitization library if one exists)

**Container:**
1. Verify the `FROM` line references the intended new base image
2. If possible, inspect the built image layers

**DAST:**
1. The regression test IS the verification — if it passes, the exploit is blocked
2. If the app runs locally: manually replay the request and inspect the response

**Server:**
1. IaC validation tools (terraform validate, etc.)
2. Manual review of the config change

## Handling Low Test Coverage

When the project has low test coverage (<50%):

1. **Still run whatever tests exist.** Even 10% coverage catches some regressions.
2. **Focus new tests on the fix, not general coverage.** Don't try to bring coverage from 30% to 80%. Write the minimum tests that validate THIS fix.
3. **For SAST/DAST: the regression test IS the most important addition.** It both validates the fix and permanently improves coverage for security-critical code paths.
4. **For SCA: a regression test is optional.** The lockfile check is sufficient validation.
5. **Document the test gap:** In the PR body, note the project's approximate test coverage and recommend areas for improvement.

## Validation Report Format

After running all gates, document results in this format for the PR body:

```
### Validation Results

| Gate | Status | Details |
|------|--------|---------|
| Build | PASS/FAIL | {compiler output summary} |
| Existing Tests | PASS/FAIL ({N} passed, {M} failed) | {failure details if any} |
| Regression Test | ADDED/SKIPPED | {test name and what it validates} |
| Fix Verification | CONFIRMED/PARTIAL | {how verified — lockfile check, data flow trace, etc.} |
```

## Leave the Codebase Better

Every remediation PR should leave the codebase with **more test coverage than it found**. Even if the project has poor coverage, the security-critical code paths you touch should be covered when you're done. This is both validation for the current fix and lasting value for the customer.
