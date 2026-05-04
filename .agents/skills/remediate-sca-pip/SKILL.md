---
name: remediate-sca-pip
description: >
  Remediate SCA vulnerabilities in Python projects using pip, poetry, or uv.
  Handles dependency upgrades in requirements.txt, pyproject.toml, setup.py/cfg,
  and lockfile regeneration. Use when given Snyk SCA findings for a Python repository.
---

# SCA Remediation — Python (pip / poetry / uv)

## Environment Constraints

- **No external internet access.** All packages resolve through internal Artifactory PyPI mirror.
- **No scanner CLI available** (no `pip-audit`). Validation is build/test based.
- `pip.conf` or poetry/uv config must point at the internal index URL.

## Step 1: Understand the Project Structure

1. Identify the package manager and dependency files:
   - `requirements.txt` / `requirements-*.txt` → pip
   - `pyproject.toml` with `[tool.poetry]` → poetry
   - `pyproject.toml` with `[project]` → pip/uv (PEP 621)
   - `setup.py` / `setup.cfg` → setuptools
   - `Pipfile` → pipenv
2. Check for lockfiles: `poetry.lock`, `requirements.lock`, `uv.lock`
3. Check for virtual environment setup: `venv/`, `.venv/`, `tox.ini`
4. Check Python version requirements: `python_requires` in `pyproject.toml` or `setup.cfg`

## Step 2: Analyze the Findings

For each finding:
1. Read `package`, `current_version`, `fix_version`, `dependency_path`
2. Determine if direct or transitive
3. For pinned deps (e.g., `requests==2.28.0`): the fix is updating the pin
4. For ranged deps (e.g., `requests>=2.25`): check if the range already allows `fix_version` — if so, only the lockfile needs updating

## Step 3: Implement Fixes

### requirements.txt (pip)
1. Find the package line and update the version:
   ```
   # Before
   requests==2.28.0
   # After
   requests==2.31.0
   ```
2. For transitive deps not in requirements.txt: add an explicit pin to force the version
3. Run `pip install -r requirements.txt` to resolve via Artifactory

### pyproject.toml (poetry)
1. Update the version constraint in `[tool.poetry.dependencies]`:
   ```toml
   [tool.poetry.dependencies]
   requests = "^2.31.0"
   ```
2. Run `poetry lock` to regenerate the lockfile
3. Run `poetry install` to install
4. If the version doesn't exist in the internal index: skip, document as blocked

### pyproject.toml (PEP 621 / uv)
1. Update the version in `[project.dependencies]`:
   ```toml
   [project]
   dependencies = [
       "requests>=2.31.0",
   ]
   ```
2. Run `uv lock` or `pip install -e .` to resolve
3. If using `uv`: `uv sync` to update the lockfile and install

### Transitive dependency pinning
If the vulnerable package is transitive and not in the direct dependency list:
- poetry: `poetry add {package}@{fix_version}` (adds as direct dep to force version)
- pip: Add to `constraints.txt` and install with `-c constraints.txt`
- uv: Add to `[tool.uv.override-dependencies]` if supported, or add as direct dep

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Import check:** `python -c "import {package}"` — must succeed
2. **Lockfile check:** Search lockfile for the vulnerable version string — must NOT appear
3. **Tests:** Run `pytest` (or project's test command)
4. **Linting (if configured):** Run `ruff check` or `flake8` to ensure no import issues

## Step 5: Create PR

Use the SCA PR body template from `templates/pr-body-sca.md`.

Branch name: `remediation/sca/{short-description}`
Commit message: `fix(deps): upgrade {package} from {old} to {new} to address {N} CVEs`
