---
name: remediate-sast-managed
description: >
  Remediate SAST (Static Application Security Testing) vulnerabilities in
  Java, C#/.NET, Python, JavaScript, or TypeScript codebases. Covers common
  vulnerability classes: SQL injection, XSS, path traversal, command injection,
  insecure deserialization, XXE, SSRF, and insecure cryptography. Use when
  given Snyk SAST/Code findings for a managed-language repository.
---

# SAST Remediation — Managed Languages (Java / C# / Python / JS / TS)

## Environment Constraints

- **No external internet access.** Cannot look up CVE details or documentation online.
- **No scanner CLI available.** Cannot re-run Snyk Code after fixing. Validation is via code review, build, and tests.
- All context about the vulnerability must come from the provided findings.

## Step 1: Understand the Findings

For each SAST finding:
1. Read `rule_id`, `affected_file`, `affected_line`, `title`, `description`
2. Identify the **vulnerability class** (CWE):
   - CWE-89: SQL Injection
   - CWE-79: Cross-Site Scripting (XSS)
   - CWE-22: Path Traversal
   - CWE-78: OS Command Injection
   - CWE-502: Insecure Deserialization
   - CWE-611: XXE (XML External Entity)
   - CWE-918: Server-Side Request Forgery (SSRF)
   - CWE-327/CWE-328: Insecure Cryptographic Algorithm
   - CWE-798: Hard-coded Credentials
   - CWE-200: Information Exposure
3. Identify the **data flow**: trace the tainted input from source (user input) to sink (dangerous function call)

## Step 2: Trace the Vulnerable Code Path

Before writing any fix:
1. Open the `affected_file` at `affected_line`
2. Trace **backwards** from the sink to find where user input enters:
   - HTTP request parameters, headers, body
   - File reads, environment variables
   - Database query results used in subsequent queries
3. Trace **forwards** to understand what the sink does:
   - Does it execute a query? Render HTML? Execute a command? Write a file?
4. Understand the **context**: Is this in a controller, service, utility, middleware?

## Step 3: Apply the Fix

### SQL Injection (CWE-89)

**Fix: Use parameterized queries / prepared statements.**

- **Java (JDBC):** Replace string concatenation with `PreparedStatement`
- **Java (JPA/Hibernate):** Use named parameters (`:paramName`) instead of string concatenation
- **C# (ADO.NET):** Use `SqlParameter` with `SqlCommand`
- **C# (EF Core):** Use `FromSqlInterpolated` instead of `FromSqlRaw` with concatenation
- **Python:** Use parameterized queries with `%s` or `?` placeholders (DB-API 2.0)
- **JS/TS (node-postgres, mysql2):** Use parameterized queries with `$1` or `?` placeholders
- **ORM (any language):** Prefer ORM query builder methods over raw SQL

### Cross-Site Scripting — XSS (CWE-79)

**Fix: Encode output, not input. Use context-appropriate encoding.**

- **Java (JSP):** Use `<c:out>` or `fn:escapeXml()` instead of `${}` in JSP
- **Java (Thymeleaf):** Use `th:text` (auto-escapes) instead of `th:utext`
- **C# (Razor):** Razor auto-encodes by default; check for `@Html.Raw()` usage and remove it unless justified
- **Python (Jinja2):** Jinja2 auto-escapes by default when enabled; check for `|safe` filter usage
- **JS/TS (React):** React auto-escapes by default; check for `dangerouslySetInnerHTML` usage
- **JS/TS (Express/template engines):** Ensure template engine has auto-escaping enabled

### Path Traversal (CWE-22)

**Fix: Validate and canonicalize paths. Reject `..` sequences.**

- Resolve the full canonical path and verify it starts with the expected base directory
- **Java:** `Paths.get(base).resolve(userInput).normalize()` then check `.startsWith(base)`
- **C#:** `Path.GetFullPath(Path.Combine(baseDir, userInput))` then check `.StartsWith(baseDir)`
- **Python:** `os.path.realpath(os.path.join(base, user_input))` then check `.startswith(base)`
- **JS/TS:** `path.resolve(base, userInput)` then check `.startsWith(base)`

### Command Injection (CWE-78)

**Fix: Avoid shell execution. Use parameterized subprocess calls.**

- **Java:** Use `ProcessBuilder` with argument list, NOT `Runtime.exec(String)` with a single string
- **C#:** Use `Process.Start` with `Arguments` set properly, avoid `cmd /c` with concatenation
- **Python:** Use `subprocess.run([cmd, arg1, arg2])` with a list, NOT `shell=True`
- **JS/TS:** Use `child_process.execFile` or `spawn` with argument array, NOT `exec` with string

### Insecure Deserialization (CWE-502)

**Fix: Restrict deserialization to known safe types.**

- **Java:** Configure `ObjectInputStream` with a whitelist filter, or switch to a safe format (JSON)
- **C#:** Avoid `BinaryFormatter`. Use `JsonSerializer` with type validation
- **Python:** Avoid `pickle.loads()` on untrusted data. Use `json.loads()` instead
- **JS/TS:** Avoid `eval()` or `Function()` for deserialization. Use `JSON.parse()`

### XXE — XML External Entity (CWE-611)

**Fix: Disable external entity processing in XML parsers.**

- **Java:** Set `XMLConstants.FEATURE_SECURE_PROCESSING`, disable DTD and external entities
- **C#:** Use `XmlReaderSettings` with `DtdProcessing.Prohibit` and `XmlResolver = null`
- **Python:** Use `defusedxml` library or configure `lxml` with `resolve_entities=False`

### SSRF — Server-Side Request Forgery (CWE-918)

**Fix: Validate and restrict outgoing URLs.**

- Allowlist permitted domains/IP ranges
- Block internal/private IP ranges (10.x, 172.16-31.x, 192.168.x, 127.x, ::1)
- Do not follow redirects blindly — validate the redirect target too

### Insecure Cryptography (CWE-327/328)

**Fix: Replace weak algorithms with strong alternatives.**

- MD5/SHA1 for hashing → SHA-256 or SHA-3
- DES/3DES/RC4 → AES-256-GCM
- RSA with small key → RSA-2048 minimum, prefer RSA-4096
- ECB mode → GCM or CBC with HMAC

### Hard-coded Credentials (CWE-798)

**Fix: Move credentials to environment variables or a secrets manager.**

- Remove the hard-coded value
- Replace with `System.getenv()` / `Environment.GetEnvironmentVariable()` / `os.environ` / `process.env`
- Note in the PR body that the credential value should be rotated since it was in source code

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Build:** Must compile/transpile successfully
2. **Existing tests:** Must pass — the fix should not break existing functionality
3. **Write a regression test** for each fix:
   - Create a test that sends malicious input through the previously-vulnerable code path
   - Assert that the input is properly sanitized/rejected/encoded
   - Example for SQL injection: test that a parameter value containing `'; DROP TABLE users; --` does not alter the query structure
4. **Manual code review:** Re-read the fixed code path end-to-end to confirm the tainted data can no longer reach the sink unsanitized

## Step 5: Create PR

Use the PR body template from `templates/pr-body-sast.md`.

Branch name: `remediation/sast/{short-description}`
Commit message: `fix(security): remediate {CWE-XX} {vulnerability type} in {file}`
