---
name: remediate-sca-npm
description: >
  Remediate SCA (Software Composition Analysis) vulnerabilities in JavaScript
  or TypeScript projects using npm or yarn. Handles dependency upgrades in
  package.json, resolves lockfile changes, and validates via build and tests.
  Use when given Snyk SCA findings for a JS/TS repository.
---

# SCA Remediation — npm / yarn

## Environment Constraints

- **No external internet access.** All packages resolve through internal Artifactory.
- **No scanner CLI available** (no `npm audit`, no `snyk test`). Validation is lockfile-based.
- The `.npmrc` (or `.yarnrc.yml`) must already be configured to point at the internal registry.

## Step 1: Understand the Project Structure

Before making changes:
1. Identify the package manager: check for `package-lock.json` (npm), `yarn.lock` (yarn v1), or `.yarnrc.yml` + `yarn.lock` (yarn v2+)
2. Check for workspaces (monorepo): look for `"workspaces"` in root `package.json`
3. If monorepo: identify which workspace(s) contain the vulnerable dependency

## Step 2: Analyze the Findings

For each finding provided by the orchestrator:
1. Read the `package`, `current_version`, `fix_version`, and `dependency_path` fields
2. Determine if the dependency is **direct** (appears in `package.json`) or **transitive** (only in lockfile)
3. For direct deps: the fix is to update the version range in `package.json`
4. For transitive deps:
   - If the parent direct dependency has a newer version that pulls in the fix: upgrade the parent
   - If not: use `overrides` (npm 8.3+) or `resolutions` (yarn) to force the version

## Step 3: Implement Fixes

### Direct dependency upgrades
1. Edit `package.json`: update the version range to include `fix_version`
   - If current is `"^4.17.19"` and fix is `4.17.21`, update to `"^4.17.21"`
   - For major version bumps: update to `"^{fix_version}"` and note as potentially breaking
2. In monorepos: update the dependency in the specific workspace `package.json`, not the root (unless it's hoisted)

### Transitive dependency overrides
For npm (>=8.3), add an `overrides` block to the root `package.json`:
```json
{
  "overrides": {
    "vulnerable-pkg": "{fix_version}"
  }
}
```

For yarn, add a `resolutions` block:
```json
{
  "resolutions": {
    "vulnerable-pkg": "{fix_version}"
  }
}
```

### Resolve dependencies
Run `npm install` (or `yarn install`). This must succeed through Artifactory.

If it fails:
- Check that the `fix_version` exists in the internal Artifactory registry
- If the version doesn't exist in Artifactory: **skip this finding**, document as blocked with reason "fix version not available in internal registry"
- If there's a peer dependency conflict: attempt to resolve by upgrading the conflicting peer dep. If unresolvable, document as blocked

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Lockfile check:** Search the new `package-lock.json` / `yarn.lock` for the vulnerable package+version string. It must NOT appear. Use `grep` to verify.
2. **Version verification:** Confirm the installed version matches or exceeds `fix_version` by checking the lockfile entry for the package.
3. **Build:** Run the project's build command (typically `npm run build` or `yarn build`). Must succeed.
4. **Tests:** Run the project's test command (typically `npm test` or `yarn test`).
   - If tests pass: proceed
   - If tests fail: determine if failures are pre-existing (check if they fail on the main branch without your changes) or caused by the upgrade
   - If caused by the upgrade and the fix is obvious (e.g., updated API): fix it
   - If caused by the upgrade and complex: document as partially blocked, create the PR with what works

## Step 5: Write Regression Tests

If the project has a test framework set up (jest, vitest, mocha, etc.):
- For each dependency upgrade that had a security vulnerability (not just a version bump): add a test that exercises the previously-vulnerable code path if practical
- If the vulnerable code path is not directly testable (e.g., it's deep in a transitive dependency): skip this step

## Step 6: Create PR

Use the PR body template in `templates/pr-body-sca.md`.

Branch name: `remediation/sca/{short-description}`
Example: `remediation/sca/upgrade-lodash-express`

Commit message format: `fix(deps): upgrade {package1}, {package2} to address {N} CVEs`
