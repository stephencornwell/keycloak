## Security: SCA Dependency Remediation (Maven/Gradle)

### Summary

This PR upgrades {N} dependencies to address {M} known vulnerabilities identified by Snyk SCA scanning.

### Changes

| Package (groupId:artifactId) | Previous Version | New Version | CVEs Addressed | Direct/Transitive | Fix Method |
|------------------------------|-----------------|-------------|---------------|-------------------|------------|
| {group:artifact} | {old} | {new} | {CVE-IDs} | {direct/transitive} | {version bump / dependencyManagement override / property override / Gradle constraint} |

### Vulnerability Details

| CVE | Severity | Package | Description |
|-----|----------|---------|-------------|
| {CVE-ID} | {CRITICAL/HIGH/MEDIUM/LOW} | {package} | {short description} |

### Validation

- [ ] `mvn dependency:tree` / `gradle dependencies` no longer shows vulnerable version(s)
- [ ] Build succeeds (`mvn compile` / `gradle compileJava`)
- [ ] Tests pass (`mvn test` / `gradle test`)
- [ ] No new compilation warnings introduced

### Test Results

```
{paste test output summary here}
```

### Findings Not Addressed

| Finding ID | Reason |
|------------|--------|
| {id} | {fix version not in Artifactory / breaking API change / requires major version upgrade} |

### Notes

{Any additional context about Spring Boot property overrides, multi-module structure, or areas needing manual review}
