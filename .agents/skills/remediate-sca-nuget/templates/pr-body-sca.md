## Security: SCA Dependency Remediation (.NET/NuGet)

### Summary

This PR upgrades {N} NuGet packages to address {M} known vulnerabilities identified by Snyk SCA scanning.

### Changes

| Package | Previous Version | New Version | CVEs Addressed | Direct/Transitive | Files Modified |
|---------|-----------------|-------------|---------------|-------------------|----------------|
| {package} | {old} | {new} | {CVE-IDs} | {direct/transitive} | {.csproj or Directory.Packages.props} |

### Vulnerability Details

| CVE | Severity | Package | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {CRITICAL/HIGH/MEDIUM/LOW} | {package} | {short description} |

### Validation

- [ ] `dotnet restore` succeeds via internal NuGet feed
- [ ] `dotnet build` succeeds with no errors or version conflict warnings
- [ ] `dotnet test` passes
- [ ] `dotnet list package --include-transitive` confirms fix versions

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {fix version not in internal NuGet feed / breaking API change / ...} |
