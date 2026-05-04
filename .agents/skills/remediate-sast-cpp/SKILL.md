---
name: remediate-sast-cpp
description: >
  Remediate SAST vulnerabilities in C/C++ codebases. Focuses on memory safety
  issues (buffer overflows, use-after-free, double-free, integer overflows,
  format string vulnerabilities) as well as standard injection and crypto
  issues. C/C++ SAST fixes are high-risk — apply conservatively with smaller
  PRs. Use when given Snyk SAST/Code findings for a C/C++ repository.
---

# SAST Remediation — C/C++ (Memory Safety Focus)

## Environment Constraints

- **No external internet access.** Cannot reference documentation online.
- **No scanner CLI available.** Validation is build/test based.
- **Higher risk than managed languages.** C/C++ SAST fixes can introduce new crashes, memory corruption, or undefined behavior if done incorrectly. Apply fixes conservatively.

## Safety Rules for C/C++ Fixes

1. **Keep PRs small.** Maximum 3 SAST findings per PR. Memory safety fixes need careful review.
2. **Never change function signatures** unless the fix absolutely requires it — callers may break.
3. **Preserve existing error handling patterns.** If the codebase uses error codes, don't switch to exceptions (or vice versa).
4. **Compile with warnings enabled** (`-Wall -Wextra`) and ensure no new warnings are introduced.
5. **If the project has AddressSanitizer/UBSan configurations**, run tests with them enabled.

## Step 1: Understand the Findings

For each finding:
1. Read `rule_id`, `affected_file`, `affected_line`, `title`, `description`
2. Classify the vulnerability:
   - **Memory safety:** buffer overflow, use-after-free, double-free, null deref, uninitialized memory
   - **Format string:** `printf(user_input)` without format specifier
   - **Integer issues:** integer overflow, sign conversion, truncation
   - **Injection:** command injection via `system()`, `popen()`
   - **Crypto:** weak algorithms, insufficient key sizes

## Step 2: Trace the Vulnerable Code

1. Open the file and read the surrounding function (not just the flagged line)
2. Understand the **ownership model**: who allocates? who frees? who holds references?
3. Check for existing patterns: does the codebase use smart pointers (C++)? RAII? Manual malloc/free?
4. Read the function's callers to understand how the buffer/pointer is used after this point

## Step 3: Apply the Fix

### Buffer Overflow (CWE-120, CWE-119)

See `examples/buffer-overflow-fix.md` for a complete worked example.

Key principles:
- Replace unbounded copies (`strcpy`, `sprintf`, `gets`) with bounded versions (`strncpy`, `snprintf`, `fgets`)
- **Always null-terminate** after bounded copy — `strncpy` does NOT null-terminate if source >= n
- **Calculate buffer sizes correctly** — account for null terminator
- For C++: prefer `std::string`, `std::vector`, `std::array` over raw buffers
- If the function receives a buffer + size parameter: use the size parameter, don't assume

### Use-After-Free (CWE-416)

See `examples/use-after-free-fix.md` for a complete worked example.

Key principles:
- **Set pointer to NULL after free** — prevents accidental reuse
- **Fix the ownership bug**, not just the symptom — determine who should own the memory
- Common patterns:
  - Callback holds reference to freed object → ensure object outlives callback registration
  - List/tree removal frees node but iterator still holds pointer → restructure iteration
  - Error path frees memory but success path uses it → ensure cleanup is consistent
- For C++: use `std::unique_ptr` or `std::shared_ptr` to make ownership explicit

### Double-Free (CWE-415)

- Set pointer to NULL after first free: `free(ptr); ptr = NULL;` — `free(NULL)` is safe
- Check for multiple code paths that both call `free()` on the same pointer
- For C++: use smart pointers — they handle this automatically

### Null Pointer Dereference (CWE-476)

- Add null check before dereference
- Check if the null can come from a failed allocation (`malloc` returns NULL on failure)
- Propagate the error appropriately (return error code, set errno, etc.)

### Format String (CWE-134)

- **Never pass user input as the format string to printf-family functions**
- Fix: `printf(user_input)` → `printf("%s", user_input)`
- Also applies to `syslog`, `fprintf`, `snprintf`, `wprintf`, etc.

### Integer Overflow (CWE-190)

- Check for arithmetic operations on user-controlled values before using as sizes/indices
- Add overflow checks: `if (a > SIZE_MAX - b) { /* overflow */ }`
- For multiplication: `if (a != 0 && b > SIZE_MAX / a) { /* overflow */ }`
- Use safe integer libraries if available in the project

### Command Injection (CWE-78)

- Replace `system()` and `popen()` with `execve()` / `posix_spawn()` with argument arrays
- If shell execution is required: strict allowlist validation of the command, no user input in shell metacharacters

### Insecure Cryptography (CWE-327)

- Replace MD5/SHA1 → SHA-256 (check which crypto library the project uses: OpenSSL, libsodium, mbedtls, etc.)
- Replace DES/3DES → AES-256
- Ensure the replacement uses the same library's API to minimize code churn

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Compile with warnings:** `gcc -Wall -Wextra -Werror` or equivalent. No new warnings.
2. **Run existing tests:** `ctest`, `make test`, or project-specific test command
3. **AddressSanitizer (if available):** If the project supports it, run:
   ```bash
   cmake -DCMAKE_C_FLAGS="-fsanitize=address" -DCMAKE_CXX_FLAGS="-fsanitize=address" ..
   make && ctest
   ```
4. **Write a regression test** if practical:
   - For buffer overflow: test with input at and beyond boundary length
   - For use-after-free: test the lifecycle scenario that triggered the bug
   - For format string: test with input containing `%s%s%s%s`
5. **Manual review:** Re-read the fixed function and its callers. Confirm:
   - Buffer sizes are correct
   - Null termination is handled
   - Ownership is clear
   - Error paths are consistent

## Step 5: Create PR

Use the PR body template from `templates/pr-body-sast-cpp.md`.

Branch name: `remediation/sast/{short-description}`
Commit message: `fix(security): remediate {CWE-XX} {vulnerability type} in {file}`

**Include in PR description:** explicit note that this is a C/C++ memory safety fix requiring careful review.
