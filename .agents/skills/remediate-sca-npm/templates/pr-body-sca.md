## Security: SCA Dependency Remediation

### Summary

This PR upgrades {N} dependencies to address {M} known vulnerabilities identified by Snyk SCA scanning.

### Changes

| Package | Previous Version | New Version | CVEs Addressed | Direct/Transitive |
|---------|-----------------|-------------|---------------|-------------------|
| {package} | {old} | {new} | {CVE-IDs} | {direct/transitive} |

### Vulnerability Details

| CVE | Severity | Package | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {CRITICAL/HIGH/MEDIUM/LOW} | {package} | {short description} |

### Validation

- [ ] Lockfile no longer contains vulnerable version(s)
- [ ] `npm install` / `yarn install` succeeds via internal Artifactory
- [ ] Build succeeds (`npm run build` / `yarn build`)
- [ ] Existing tests pass (`npm test` / `yarn test`)
- [ ] No new warnings or deprecation notices introduced

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {fix version not in Artifactory / peer dep conflict / major breaking change} |

### Notes

{Any additional context about breaking changes, API differences, or areas that need manual review}
