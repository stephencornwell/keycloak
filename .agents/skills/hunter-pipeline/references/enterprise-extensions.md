# Enterprise Integration Extensions

These extensions are optional. The core pipeline (Stages 1–7) works standalone with no configuration beyond listing repos. The extensions below add enterprise integration capabilities when the execution environment supports them.

---

## Extension A — Active Context Fetching via API / MCP

Instead of pasting supplemental inputs manually, the orchestrator can fetch prior findings programmatically.

**To enable:** Add the following block after the supplemental inputs section when invoking the pipeline:

```
**Context sources (API/MCP):**
- Iris API: GET https://iris.internal.example.com/api/v1/findings?repo={repo}&status=open
- Scanner MCP: tool `get_scan_results` on MCP server `security-scanner`
- Vuln DB API: GET https://vulndb.internal.example.com/api/cves?package={pkg}&version={ver}
```

**How it works:** Before Stage 1, the orchestrator writes and executes a script that calls each API endpoint (handling pagination, auth, errors) or calls MCP tools directly. Results merge with any pasted supplemental inputs into unified context. If a fetch fails, the pipeline proceeds without that source — it never blocks on optional context.

**Self-scripted API pattern (recommended for simple fetches):** Write a Python script inline that calls the API, parses the JSON, and saves it. More effective than MCP for straightforward data retrieval because the agent can adapt to whatever API shape exists.

**MCP tool pattern (recommended for governed access):** The enterprise stands up an MCP server with specific tools (e.g., `get_findings_by_repo`). The agent calls MCP tools directly. This gives the enterprise control over exactly what the agent can access and how.

---

## Extension B — Structured Output Publishing (Kafka / Ticketing / Notifications)

Instead of file-only output, the orchestrator can publish structured results to enterprise systems.

**To enable:** Add the following block after the supplemental inputs section:

```
**Output destinations:**
- Kafka webhook: POST https://kafka-webhook.internal.example.com/security-findings
- Ticketing MCP: tool `create_issue` on MCP server `jira`
- Slack MCP: tool `post_message` on MCP server `slack` channel `#security-findings`
```

**How it works:** After Stage 7, the orchestrator produces a machine-readable `findings.json` with the following per-finding verdict structure:

```json
{
  "id": "BILL-AUTHZ-001",
  "verdict": {
    "discovery": "newly_discovered | preexisting_known | preexisting_resolved",
    "static_validation": "confirmed_exploitable | likely_exploitable | potential_issue | false_positive",
    "dynamic_validation": "dynamically_confirmed | dynamically_blocked | partially_testable | setup_blocked | not_tested",
    "remediation": "remediated | partially_remediated | deferred | blocked | not_attempted",
    "fix_verified": "confirmed_effective | likely_effective | inconclusive | not_verified",
    "pr_raised": true,
    "pr_url": "https://github.com/..."
  }
}
```

**Kafka publishing:** POST `findings.json` to the Kafka webhook service — a simple HTTP endpoint the enterprise hosts that accepts JSON and produces to Kafka. The agent does NOT need native Kafka client access, just HTTP POST capability.

**Ticketing:** For each unresolved confirmed/likely finding, create a Jira ticket via MCP with finding ID, severity, affected files, exploit path, and recommended fix.

**Notifications:** Post a pipeline summary to Slack via MCP — counts, top findings, PR link, report link.

---

## Extension C — Forked OSS Repos as Scan Targets

For open-source dependency vulnerability analysis beyond lockfile auditing, the enterprise can fork the OSS repos they depend on and add them as scan targets.

**To enable:** Add forked repos to the repositories list when invoking the pipeline. From the pipeline's perspective, each fork is just another repository. The domain map will include them with domain names like `OSS-{package-name}`.

---

## Extension D — Feedback Loop (Multi-Run Context)

When running the pipeline on a schedule, each run's output becomes the next run's supplemental input.

**Pattern:** After each run, save `findings.json` to a historical findings store. On the next scheduled run, fetch the previous run's findings (via Extension A) and feed them as supplemental inputs. The pipeline will:

- Deduplicate against previously known findings
- Detect regressions (previously fixed issues that reappeared)
- Track trends (new findings per run, remediation velocity)
- Avoid re-reporting already-known issues
