## Security: Container Image Remediation

### Summary

This PR updates container base images and/or OS packages to address {N} vulnerabilities identified by Aqua/Trivy scanning.

### Base Image Changes

| Dockerfile | Stage | Previous Image | New Image | CVEs Resolved |
|------------|-------|---------------|-----------|---------------|
| {Dockerfile path} | {build/runtime} | {old FROM} | {new FROM} | {count} |

### OS Package Changes

| Package | Previous Version | New Version | CVEs Resolved |
|---------|-----------------|-------------|---------------|
| {pkg} | {old} | {new} | {CVE-IDs} |

### Vulnerability Details

| CVE | Severity | Package | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {sev} | {package} | {description} |

### Validation

- [ ] `docker build` succeeds
- [ ] Image starts and health check passes (if applicable)
- [ ] Existing container tests pass (if applicable)
- [ ] Image size is reasonable (not significantly larger)

### Build Output

```
{paste relevant docker build output here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {base image tag not in internal registry / no fix available / application-layer issue — needs SCA fix} |

### Notes

{Any details about multi-stage build changes, ABI compatibility for compiled languages, or registry configuration}
