## Security: SCA Dependency Remediation (C/C++)

### Summary

This PR addresses {M} known vulnerabilities in C/C++ dependencies.

### Changes

| Library | Previous Version | New Version | CVEs Addressed | Dep Method | Status |
|---------|-----------------|-------------|---------------|------------|--------|
| {library} | {old} | {new} | {CVE-IDs} | {conan/vcpkg/vendored/submodule} | {fixed/blocked} |

### Vulnerability Details

| CVE | Severity | Library | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {sev} | {lib} | {description} |

### Validation

- [ ] Build succeeds (cmake/make/msbuild)
- [ ] Tests pass (ctest/make test)
- [ ] No linker errors or ABI incompatibilities

### Test Results

```
{paste build + test output here}
```

### Findings Requiring Manual Intervention

| Finding ID | Library | Current → Fix Version | Why Blocked |
|------------|---------|----------------------|-------------|
| {id} | {lib} | {old} → {new} | {vendored source needs manual replacement / version not in Artifactory / ...} |

### Notes

{Details about vendored source locations, submodule references, or infrastructure changes needed}
