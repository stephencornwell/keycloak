# Customer Input Questionnaire

Before piloting these skills on real repositories, we need customer input on the items below. These are areas where the skills have placeholders or assumptions that must be validated against the customer's actual environment.

---

## 1. Artifactory Configuration (CRITICAL — blocks all work)

The skills assume all package managers route through an internal Artifactory instance. We need:

- [ ] **Artifactory base URL** (e.g., `https://artifactory.company.com`)
- [ ] **npm registry URL** (e.g., `https://artifactory.company.com/api/npm/npm-remote/`)
- [ ] **PyPI index URL** (e.g., `https://artifactory.company.com/api/pypi/pypi-remote/simple/`)
- [ ] **Maven repository URL** (e.g., `https://artifactory.company.com/libs-release/`)
- [ ] **NuGet feed URL** (e.g., `https://artifactory.company.com/api/nuget/v3/nuget-remote/`)
- [ ] **Docker registry URL** (e.g., `artifactory.company.com/docker/`)
- [ ] **Conan/vcpkg remote URL** (if C/C++ projects use these)
- [ ] **Authentication mechanism**: Do package managers authenticate via tokens, certificates, or embedded credentials? Are the tokens per-user or service-account?

**Why this matters:** Every SCA and Container remediation skill runs package install commands. If the registry URLs or auth are wrong, every install will fail.

---

## 2. Scanner Export Formats (CRITICAL — blocks orchestrator)

The `normalize-findings.py` script supports common export formats, but we should confirm the exact export each tool produces:

- [ ] **Snyk SCA:** What export command do they use? `snyk test --all-projects --json`? Or do they export from the Snyk web UI? The JSON schema differs slightly between CLI and web exports.
- [ ] **Snyk SAST/Code:** JSON or SARIF format? CLI export or web UI export?
- [ ] **Aqua container scanning:** Do they use Aqua Enterprise or Trivy? The JSON schemas differ. Do they scan images locally or pull results from Aqua's server?
- [ ] **Bright DAST:** What's their export format — JSON? CSV? Can they provide a sample export (redacted) so we can validate the normalization script?
- [ ] **Tenable:** Do they use Tenable.io or Tenable.sc? JSON export via API or CSV from the web UI?
- [ ] **Can they provide one sample export from each tool** (redacted/anonymized)? This lets us validate the normalization script before running against real data.

**Why this matters:** If the JSON field names don't match what the script expects, the orchestrator will parse garbage or miss findings.

---

## 3. Repository & Build Environment Details (HIGH — affects fix quality)

For each target repository:

- [ ] **Source control platform:** GitHub, GitLab, Bitbucket, Azure DevOps? (affects PR creation)
- [ ] **Branch protection rules:** Are there required reviewers, CI checks, or approval gates on the main branch?
- [ ] **CI/CD system:** What runs the build/test pipeline? Jenkins, GitHub Actions, GitLab CI, Azure Pipelines?
- [ ] **Build commands per project:** We'll discover these from the repo, but a cheat sheet helps (e.g., "Project X uses `mvn -pl module-a package`, not just `mvn package`")
- [ ] **Test commands per project:** Same — especially if there are special flags or test profiles
- [ ] **Multi-repo dependencies:** Are any repos tightly coupled? (e.g., shared internal libraries where upgrading a dep in library A requires updating consumers B and C)
- [ ] **Monorepo structure:** Do any repos contain multiple independently-deployable services?

**Why this matters:** Build/test commands are the primary validation mechanism. Wrong commands = false confidence in the fix.

---

## 4. C/C++ Specific (HIGH — if C/C++ repos are in scope)

C/C++ dependency management is highly variable. We need to understand:

- [ ] **Which C/C++ dependency management do they use?** Conan, vcpkg, CMake FetchContent, vendored source, git submodules, system packages, or a mix?
- [ ] **For vendored libraries:** Is there a process for updating them? Are newer versions available internally, or would they need to be brought in?
- [ ] **Compiler toolchain:** GCC? Clang? MSVC? Version? (Affects warning flags and language standard support)
- [ ] **Build system:** CMake, Make, MSBuild, Bazel, other?
- [ ] **Do they run AddressSanitizer / UBSan / Valgrind in CI?** If so, we should run the same in validation
- [ ] **Static analysis tools already in use:** cppcheck, clang-tidy, Coverity? (Helps us avoid duplicating or conflicting with existing checks)

**Why this matters:** C/C++ SCA findings are the hardest to remediate automatically. Without knowing the dep management approach, most C/C++ SCA findings will be flagged as "needs manual intervention."

---

## 5. Devin Environment Configuration (HIGH — setup prerequisite)

- [ ] **Will Devin have access to the internal Artifactory?** Network connectivity from Devin's VM to the internal registry is required.
- [ ] **Docker available on Devin VM?** Required for Container remediation validation.
- [ ] **JDK version(s) needed?** Java projects may require specific JDK versions (8, 11, 17, 21).
- [ ] **dotnet SDK version(s) needed?** .NET projects may require specific SDK versions (6.0, 7.0, 8.0).
- [ ] **Python version(s) needed?** Different projects may need different Python versions.
- [ ] **Node.js version(s) needed?** Same — version requirements vary.
- [ ] **C/C++ toolchain setup:** gcc/g++, cmake, make, and any project-specific build dependencies.
- [ ] **Pre-configured credentials for Artifactory?** Should be set up as Devin org-level secrets or per-session secrets.

**Why this matters:** If the build environment isn't set up correctly, every child session will fail at the build step.

---

## 6. DAST Endpoint Mapping (MEDIUM — affects DAST remediation)

- [ ] **Can the application(s) run locally in a dev/test mode?** If so, DAST fixes can be validated by replaying the exploit request locally.
- [ ] **Is there a mapping of external URLs to internal services?** (e.g., `api.company.com/v2/users` maps to the `user-service` repo, endpoint `/users`)
- [ ] **API gateway / reverse proxy in front of services?** URL paths may be rewritten between what Bright sees and what the application code uses.
- [ ] **Are there test accounts / test data** available for local testing? (Not credentials for production — just dev/test fixtures)

**Why this matters:** DAST findings reference URLs, not code. If we can't map URLs to handlers, we can't fix them.

---

## 7. PR & Review Process Preferences (MEDIUM — affects workflow)

- [ ] **PR naming convention:** Does the customer have a required format? (e.g., `JIRA-123: description`)
- [ ] **Required PR labels?** (e.g., `security`, `automated`)
- [ ] **Who should review security PRs?** Is there a security team, or do individual code owners review?
- [ ] **Merge strategy:** Squash merge, rebase, or merge commit?
- [ ] **Maximum acceptable PR size:** Our default is ~10-15 files. Is this appropriate, or do they prefer smaller/larger?
- [ ] **Should Devin auto-merge if CI passes,** or should all PRs wait for human review?
- [ ] **Commit message format:** Conventional commits? Ticket references required?

**Why this matters:** PRs that don't match the customer's workflow will be rejected regardless of correctness.

---

## 8. Prioritization & Scope (MEDIUM — affects planning)

- [ ] **Which repos should we start with?** Ideal pilot: one repo per language stack.
- [ ] **Severity threshold:** Should we remediate all severities, or start with Critical + High only?
- [ ] **Are there known false positives** in the scanner output they've already identified? A list would save time.
- [ ] **Are there dependencies they've already decided NOT to upgrade** (e.g., pinned for compatibility reasons)? Knowing these avoids wasted effort.
- [ ] **Timeline / batching preference:** All at once, or phased by severity then by category?

**Why this matters:** Starting with a well-chosen pilot repo validates the skills before scale-out.

---

## 9. Validation & Compliance (LOW — but may be required)

- [ ] **Do they need a formal remediation report** beyond the PR body? (e.g., for compliance/audit)
- [ ] **Is there a vulnerability tracking system** (e.g., JIRA project, ServiceNow) where resolved findings should be updated?
- [ ] **SLA requirements:** Are there contractual timelines for remediating Critical/High vulnerabilities?
- [ ] **Change management process:** Do fixes need a change ticket approved before merging?

**Why this matters:** Some environments require documentation beyond a merged PR.

---

## Suggested Pilot Plan

Once the above is answered, we recommend:

1. **Pick 1 repo per language** — ideally one each for Java, C#, Python, and JS/TS. Defer C/C++ to a second phase unless it's the primary stack.
2. **Start with SCA only** — highest automation, easiest to validate, fastest to show results.
3. **Run one repo manually** (not through orchestrator) to validate:
   - Artifactory connectivity works
   - Build/test commands are correct
   - Scanner JSON parses correctly
   - PRs match the customer's review process
4. **Then run the orchestrator** on 2-3 repos with SCA + Container findings.
5. **Add SAST in phase 2**, then DAST and Server in phase 3.

This phased approach catches environment and process issues early before scaling up.
