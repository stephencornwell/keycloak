## Security: SCA Dependency Remediation (Python)

### Summary

This PR upgrades {N} Python packages to address {M} known vulnerabilities identified by Snyk SCA scanning.

### Changes

| Package | Previous Version | New Version | CVEs Addressed | Direct/Transitive | Dep File Modified |
|---------|-----------------|-------------|---------------|-------------------|-------------------|
| {package} | {old} | {new} | {CVE-IDs} | {direct/transitive} | {requirements.txt / pyproject.toml} |

### Vulnerability Details

| CVE | Severity | Package | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {sev} | {package} | {description} |

### Validation

- [ ] `pip install` / `poetry install` / `uv sync` succeeds via internal index
- [ ] Lockfile no longer contains vulnerable version(s)
- [ ] `python -c "import {package}"` succeeds
- [ ] Tests pass (`pytest` / project test command)

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {fix version not in internal PyPI / breaking API change / ...} |
