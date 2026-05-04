---
name: remediate-container
description: >
  Remediate container image vulnerabilities identified by Aqua/Trivy scanning.
  Handles base image upgrades, multi-stage Dockerfile fixes, OS package pinning,
  and image rebuild validation. Language-agnostic — works for any containerized
  application. Use when given Aqua or Trivy container scan findings.
---

# Container Vulnerability Remediation

## Environment Constraints

- **No external internet access.** Base images and packages must be pulled from the internal Docker registry and Artifactory.
- **No scanner CLI available** (no `trivy`, no `aqua`). Validation is build-based.
- Docker must be available on the Devin VM to rebuild and verify images.
- The internal Docker registry URL is: `{INTERNAL_DOCKER_REGISTRY}` (e.g., `artifactory.internal.com/docker/`)

## Step 1: Analyze the Findings

Container vulnerabilities typically fall into two groups:

### Base image OS packages
These are vulnerabilities in packages installed in the base image (e.g., `openssl`, `zlib`, `curl` in `node:18-alpine`).

**Fix strategy:** Upgrade the base image tag to a newer version where these packages are patched. A single base image upgrade often resolves 10-50+ CVEs at once.

### Application-layer packages
These are vulnerabilities in language-specific packages installed during the build (e.g., `pip install` or `npm install` inside the Dockerfile).

**Fix strategy:** These are usually better addressed by the SCA skill for that language. Only fix application-layer issues here if they're specific to the container build context.

## Step 2: Understand the Dockerfile

1. Read the `Dockerfile` (and any `Dockerfile.*` variants)
2. Identify:
   - **Base image(s):** the `FROM` lines (there may be multiple in multi-stage builds)
   - **Build stage(s):** stages that compile code, install build-time deps
   - **Runtime stage:** the final stage that runs in production
   - **OS package installs:** `apt-get install`, `apk add`, `yum install`
   - **User-set versions:** any explicit package version pins
3. Check for a `.dockerignore` file
4. Check if there's a `docker-compose.yml` that orchestrates multiple images

## Step 3: Determine the Fix

### Base image upgrade

Group all findings by their base image. For each base image:

1. Identify the current tag: e.g., `node:18.15-alpine3.17`
2. Determine the newest patch/minor tag in the same major line:
   - Same major version (avoid breaking changes): `node:18.20-alpine3.19`
   - Check if the internal registry has the newer tag available
3. For distroless or minimal images: check if a newer digest is available

**Important for compiled languages (C/C++, Java, C#):**
Multi-stage Dockerfiles have separate build and runtime stages:
```dockerfile
FROM maven:3.9-eclipse-temurin-17 AS build   # Build stage
FROM eclipse-temurin:17-jre-alpine AS runtime # Runtime stage
```
- You may need to update BOTH base images
- The build-stage image is less critical (not deployed) but should still be current
- The runtime-stage image is what's scanned and deployed — prioritize this

### OS package pinning

If specific OS packages are flagged and a base image upgrade isn't sufficient:
```dockerfile
# Alpine
RUN apk add --no-cache \
    openssl=3.0.12-r0 \
    curl=8.4.0-r0

# Debian/Ubuntu
RUN apt-get update && apt-get install -y --no-install-recommends \
    openssl=3.0.12-1 \
    curl=8.4.0-2 \
    && rm -rf /var/lib/apt/lists/*
```

Verify these versions exist in the internal package mirrors.

### Remove unnecessary packages

If the Dockerfile installs packages that aren't needed at runtime:
```dockerfile
# Don't install build tools in the runtime image
# Move them to a build stage instead
```

## Step 4: Implement the Fix

1. Edit the `Dockerfile`:
   - Update `FROM` lines to reference the new base image tag
   - If using the internal registry: ensure the full registry path is used
     ```dockerfile
     FROM artifactory.internal.com/docker/node:18.20-alpine3.19
     ```
   - Update any pinned OS package versions
2. If `docker-compose.yml` references image tags: update those too
3. If there's a CI/CD config that builds images: check for hardcoded tags there

## Step 5: Validate

1. **Docker build:** Rebuild the image
   ```bash
   docker build -t {image-name}:remediation-test .
   ```
   Must succeed. Watch for:
   - Package resolution failures (version not in internal mirror)
   - Compilation failures (new base image may have different library versions)
   - Missing dependencies (newer base image removed a package that was previously included)

2. **Image inspection:** Verify the base image changed
   ```bash
   docker inspect {image-name}:remediation-test | grep -i "image\|created"
   ```

3. **Basic smoke test:** If the application can be started locally:
   ```bash
   docker run --rm -d -p 8080:8080 {image-name}:remediation-test
   # Wait for startup
   curl http://localhost:8080/health  # or equivalent health endpoint
   ```

4. **Run existing container tests** if the project has them (e.g., `docker-compose -f docker-compose.test.yml up`)

5. **Size check:** Ensure the new image isn't dramatically larger
   ```bash
   docker images {image-name}
   ```

## Step 6: Create PR

Use the PR body template from `templates/pr-body-container.md`.

Branch name: `remediation/container/{short-description}`
Commit message: `fix(docker): upgrade base image to address {N} container CVEs`
