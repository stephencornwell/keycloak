---
name: remediate-sca-maven
description: >
  Remediate SCA vulnerabilities in Java projects using Maven or Gradle.
  Handles direct and transitive dependency upgrades, dependencyManagement
  overrides, multi-module projects, and build validation. Use when given
  Snyk SCA findings for a Java/Maven/Gradle repository.
---

# SCA Remediation — Maven / Gradle

## Environment Constraints

- **No external internet access.** All dependencies resolve through internal Artifactory.
- **No scanner CLI available.** Validation is build/test/dependency-tree based.
- Maven `settings.xml` or Gradle's `build.gradle` must be configured with the internal Artifactory repository.

## Step 1: Understand the Project Structure

1. Determine build tool: check for `pom.xml` (Maven) or `build.gradle` / `build.gradle.kts` (Gradle)
2. Check for multi-module structure:
   - Maven: parent `pom.xml` with `<modules>` section
   - Gradle: `settings.gradle` with `include` statements
3. Identify where dependencies are declared:
   - Maven: `<dependencies>` vs `<dependencyManagement>` in parent POM
   - Gradle: `dependencies` block, potentially with a version catalog (`libs.versions.toml`)
4. Check if dependency versions are managed via properties (e.g., `<spring-boot.version>`)

## Step 2: Analyze the Findings

For each finding:
1. Read `package`, `current_version`, `fix_version`, `dependency_path`
2. Determine if **direct** or **transitive**:
   - `dependency_path` length 1-2 = direct
   - `dependency_path` length 3+ = transitive (the first entry is the project, second is the direct dep)
3. For transitive deps: identify which direct dependency brings it in

## Step 3: Implement Fixes

### Maven — Direct dependency
1. Find the `<dependency>` in `pom.xml`
2. Update the `<version>` tag
3. If the version is managed via a property (e.g., `${jackson.version}`), update the property in `<properties>`

### Maven — Transitive dependency override
Add or update the entry in the parent POM's `<dependencyManagement>`:
```xml
<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>{group}</groupId>
      <artifactId>{artifact}</artifactId>
      <version>{fix_version}</version>
    </dependency>
  </dependencies>
</dependencyManagement>
```
See `examples/pom-upgrade.md` for a complete worked example including multi-module projects.

### Gradle — Direct dependency
1. Find the dependency declaration in `build.gradle` / `build.gradle.kts`
2. Update the version string
3. If using a version catalog (`libs.versions.toml`): update the version there

### Gradle — Transitive dependency override
Add a constraint in the `dependencies` block:
```groovy
dependencies {
    constraints {
        implementation("group:artifact:${fixVersion}") {
            because("CVE-XXXX-XXXXX")
        }
    }
}
```

Or use `force` in the configurations block:
```groovy
configurations.all {
    resolutionStrategy {
        force "group:artifact:${fixVersion}"
    }
}
```

### Resolve dependencies
- Maven: `mvn dependency:resolve -U`
- Gradle: `gradle dependencies --refresh-dependencies`

If resolution fails because the version doesn't exist in Artifactory: **skip this finding**, document as blocked.

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Dependency tree check:**
   - Maven: `mvn dependency:tree | grep {vulnerable-artifact}` — the old version must NOT appear
   - Gradle: `gradle dependencies | grep {vulnerable-artifact}` — the old version must NOT appear
2. **Build:** `mvn compile` or `gradle compileJava` — must succeed
3. **Tests:** `mvn test` or `gradle test`
   - Distinguish pre-existing failures from regression
   - For upgrade-caused failures: check if it's an API change (method renamed, removed, signature changed) and attempt to fix
4. **Integration tests (if available):** `mvn verify` or `gradle integrationTest`

## Step 5: Write Regression Tests

If practical, add a test that imports or uses the previously-vulnerable component to confirm it functions correctly at the new version.

## Step 6: Create PR

Use the SCA PR body template from `templates/pr-body-sca.md`.

Branch name: `remediation/sca/{short-description}`
Commit message: `fix(deps): upgrade {package} from {old} to {new} to address {N} CVEs`
