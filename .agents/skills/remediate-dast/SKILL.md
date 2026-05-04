---
name: remediate-dast
description: >
  Remediate DAST (Dynamic Application Security Testing) vulnerabilities
  identified by Bright scanning. Maps HTTP endpoint findings back to source
  code handlers, implements fixes, and writes regression tests. Works across
  all language stacks. Use when given Bright DAST findings for a repository.
---

# DAST Vulnerability Remediation

## Environment Constraints

- **No external internet access.** Cannot reference documentation online.
- **No scanner CLI available.** Cannot re-run Bright after fixing.
- DAST findings reference HTTP endpoints (URLs), not source code. The critical first step is mapping endpoints to code.
- Validation ideally requires running the application locally, but build + regression tests are the minimum.

## Step 1: Understand the DAST Findings

DAST findings describe vulnerabilities from the attacker's perspective:
- **Endpoint:** `POST /api/v2/users/:id/profile`
- **Method:** The HTTP method
- **Vulnerability type:** XSS, SQL Injection, SSRF, etc.
- **Evidence:** The request/response that proved the vulnerability (payload sent, response received)
- **CWE:** The vulnerability classification

Unlike SAST findings, DAST findings do NOT tell you which file or line to fix. You must trace from the endpoint to the code.

## Step 2: Map Endpoints to Source Code

See `examples/endpoint-to-handler.md` for framework-specific guidance.

General approach:
1. Identify the web framework used (Express, Spring, ASP.NET, Flask/Django, etc.)
2. Find the route registration — search for the URL pattern in the codebase
3. Follow the route to the handler function
4. If there's middleware: trace through middleware chain to understand what processing happens before the handler

**Search strategies:**
```bash
# Search for the URL path in source code
grep -r "/api/v2/users" --include="*.{java,cs,py,js,ts}"

# Search for route decorators/annotations
grep -r "@RequestMapping\|@GetMapping\|@PostMapping" --include="*.java"
grep -r "@app.route\|@blueprint.route" --include="*.py"
grep -r "router.get\|router.post\|app.get\|app.post" --include="*.{js,ts}"
grep -r "\[HttpGet\]\|\[HttpPost\]\|\[Route\]" --include="*.cs"
```

## Step 3: Analyze the Vulnerable Code Path

Once you've found the handler:
1. Identify where user input enters (request params, body, headers, cookies)
2. Trace how that input flows through the handler
3. Find the sink where the vulnerability manifests:
   - XSS: input rendered in HTML response without encoding
   - SQL Injection: input concatenated into SQL query
   - SSRF: input used as URL in server-side HTTP request
   - Open Redirect: input used in redirect URL without validation
   - Header Injection: input placed in response headers without sanitization
4. Check if there's any existing sanitization that's insufficient

## Step 4: Apply the Fix

The fix patterns are the same as SAST (see `remediate-sast-managed` skill for language-specific fix guidance). The key differences in DAST remediation:

1. **You have the exploit payload** from Bright — use it to understand exactly how the vulnerability was triggered
2. **The fix must work at the HTTP layer** — the response to the malicious request must be safe
3. **Consider middleware/filter-level fixes** if the same vulnerability pattern appears across multiple endpoints:
   - Input validation middleware that runs before handlers
   - Output encoding middleware that runs after handlers
   - Security headers (CSP, X-Content-Type-Options, etc.)

### Common DAST-Specific Fixes

**Missing security headers:**
- Add `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options`
- These can often be added globally in a single middleware/filter

**CORS misconfiguration:**
- Restrict `Access-Control-Allow-Origin` to specific domains
- Don't reflect the `Origin` header value back without validation

**Cookie security flags:**
- Add `Secure`, `HttpOnly`, `SameSite=Strict` flags to session cookies

**Open redirect:**
- Validate redirect URLs against an allowlist of permitted domains
- Or restrict to relative paths only

## Step 5: Validate

Follow the `vuln-validation` skill, plus:

1. **Build:** Must succeed
2. **Write a regression test** that simulates the exploit:
   - Use the project's existing HTTP testing framework (supertest for Express, MockMvc for Spring, WebApplicationFactory for .NET, pytest + client for Flask/Django)
   - Send the malicious payload from the Bright finding (or a similar one)
   - Assert the response is safe (no reflected XSS, no SQL error, etc.)
3. **If the app can run locally:**
   - Start it
   - Replay the Bright finding's request manually (curl or similar)
   - Verify the response is safe
4. **Existing tests:** Must pass

## Step 6: Create PR

Use the PR body template from `templates/pr-body-dast.md`.

Branch name: `remediation/dast/{short-description}`
Commit message: `fix(security): remediate {CWE-XX} {vulnerability type} on {endpoint}`
