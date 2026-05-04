---
name: remediate-sca-cpp
description: >
  Remediate SCA vulnerabilities in C/C++ projects. Handles dependencies
  managed via Conan, vcpkg, CMake FetchContent, git submodules, or vendored
  source. This is the most complex SCA remediation category — many findings
  will require manual intervention. Use when given Snyk SCA findings for
  a C/C++ repository.
---

# SCA Remediation — C/C++

## Environment Constraints

- **No external internet access.** Package managers must be configured with internal Artifactory remotes.
- **No scanner CLI available.** Validation is build-based.
- This skill has a **higher rate of findings requiring manual intervention** than other SCA skills. Expect to flag more findings as blocked.

## Step 1: Identify the Dependency Management Approach

C/C++ projects use various dependency management strategies. Identify which applies:

| Indicator | Dependency Approach |
|-----------|-------------------|
| `conanfile.txt` or `conanfile.py` | Conan package manager |
| `vcpkg.json` or `vcpkg` directory | vcpkg package manager |
| `CMakeLists.txt` with `FetchContent` or `ExternalProject` | CMake-managed downloads |
| `third_party/`, `vendor/`, `extern/`, `deps/` directories with source code | Vendored source |
| `.gitmodules` file | Git submodules |
| System packages only (no local deps) | OS package manager (apt, yum) |

**Multiple approaches may coexist** in a single project.

## Step 2: Analyze the Findings

For each finding:
1. Read `package`, `current_version`, `fix_version`
2. Determine how the dependency is included (Conan, vcpkg, vendored, etc.)
3. Assess feasibility:
   - Conan/vcpkg with Artifactory: likely automatable
   - Vendored source: likely requires manual intervention (downloading new source and replacing)
   - System packages: outside scope — document as infrastructure change needed

## Step 3: Implement Fixes

### Conan
1. Edit `conanfile.txt` or `conanfile.py` to update the version:
   ```
   [requires]
   openssl/3.0.12    # was openssl/1.1.1w
   ```
2. Run `conan install .` to resolve through Artifactory
3. If the version isn't in Artifactory: skip, document as blocked

### vcpkg
1. If using a manifest (`vcpkg.json`): update the version constraint
2. If using a baseline: update `"builtin-baseline"` in `vcpkg.json` to a commit that includes the fix version
3. Run `vcpkg install` to resolve
4. If the version isn't available: skip, document as blocked

### CMake FetchContent
1. Find the `FetchContent_Declare` call in `CMakeLists.txt`
2. Update the `GIT_TAG` or `URL` to the fix version
3. **IMPORTANT:** Since there's no internet, FetchContent won't be able to download. The content must already be cached or available locally. If not: skip, document as blocked.

### Vendored Source
1. Identify the vendored directory (e.g., `third_party/libxml2/`)
2. **You cannot download the new version** (no internet). Document as:
   - "Finding requires replacing vendored source of {library} from {old} to {fix_version}"
   - "The new source must be provided manually and placed in {directory}"
   - Flag as **blocked — requires manual intervention**
3. If the vendored source is a single header file (header-only library): the replacement may be feasible if the new header is provided as an attachment. Check if it was included.

### Git Submodules
1. Check `.gitmodules` for the submodule URL
2. Update the submodule to a new commit/tag: `git submodule update` won't work without internet
3. Flag as **blocked** unless the new version is available in the internal git server

## Step 4: Validate (for fixes that were possible)

1. **Build:** Run the project's build command (`cmake --build build/`, `make`, `msbuild`, etc.)
   - Compilation must succeed
   - Watch for linker errors — a version change may add/remove symbols
2. **Tests:** Run the project's test suite (`ctest`, `make test`, etc.)
3. **Verify no ABI breaks:** If the library is dynamically linked, ensure the application still runs (not just compiles)

## Step 5: Create PR

Use the SCA PR body template from `templates/pr-body-sca.md`.

For vendored/submodule findings that could not be fixed, create a separate documentation comment in the PR listing what remains.

Branch name: `remediation/sca/{short-description}`
Commit message: `fix(deps): upgrade {package} from {old} to {new}`
