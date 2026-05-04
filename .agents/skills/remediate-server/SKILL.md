---
name: remediate-server
description: >
  Address server/infrastructure vulnerabilities identified by Tenable scanning.
  Most server findings are infrastructure-level (OS patches, SSL config, service
  hardening) and cannot be fixed in application code. This skill triages findings,
  fixes what's code-manageable (IaC, config files), and produces a remediation
  plan for infrastructure-level items. Use when given Tenable server findings.
---

# Server Vulnerability Remediation

## Environment Constraints

- **No external internet access.**
- **No access to production servers.** Devin cannot SSH into servers or apply OS patches.
- **Scope is limited to code-managed infrastructure:** Terraform, Ansible, CloudFormation, Kubernetes manifests, Helm charts, and application configuration files checked into the repository.
- Findings that require manual server administration are documented as a remediation plan, not fixed directly.

## Step 1: Triage the Findings

Server/infrastructure findings fall into categories with very different remediation paths:

### Code-fixable (Devin CAN fix these)
- **IaC misconfigurations:** Terraform, CloudFormation, Ansible, Kubernetes manifests, Helm values
- **SSL/TLS configuration in code:** Nginx configs, Apache configs, application TLS settings checked into repo
- **Security headers:** Web server configs (nginx.conf, .htaccess, web.config)
- **Firewall rules in IaC:** Security groups, network policies, firewall rules in Terraform/CloudFormation

### Infrastructure-only (Devin CANNOT fix — document and hand off)
- **Missing OS patches:** Requires patching the server (apt upgrade, yum update)
- **Outdated service versions:** Requires upgrading Apache, Nginx, OpenSSH on the server itself
- **System hardening:** sshd_config changes, kernel parameters, user account management
- **Certificate renewal:** Requires cert management tooling or manual renewal

## Step 2: Fix Code-Managed Items

### Terraform / CloudFormation

Search the repo for IaC files:
```bash
find . -name "*.tf" -o -name "*.tfvars" -o -name "*.yaml" -name "*cloudformation*" -o -name "*.json" -name "*template*"
```

Common fixes:
- **Security group too permissive (0.0.0.0/0):** Restrict CIDR ranges
- **Encryption not enabled:** Add `encrypted = true` on storage resources
- **Logging not enabled:** Add logging configuration blocks
- **Public access enabled:** Set `publicly_accessible = false`

### Kubernetes / Helm

Search for manifests:
```bash
find . -name "*.yaml" -o -name "*.yml" | xargs grep -l "kind:"
```

Common fixes:
- **Container running as root:** Add `securityContext.runAsNonRoot: true`
- **Missing resource limits:** Add `resources.limits` for CPU and memory
- **Privileged container:** Set `securityContext.privileged: false`
- **Missing network policies:** Add NetworkPolicy resources

### Nginx / Apache / Web Server Configs

If web server configs are in the repo:
- **Weak SSL protocols:** Remove TLSv1.0, TLSv1.1; require TLSv1.2+
- **Weak cipher suites:** Update to modern cipher list
- **Missing security headers:** Add in server/location blocks
- **Directory listing enabled:** Disable with `autoindex off;`

### Application TLS Configuration

If the application configures TLS programmatically:
- **Java:** Update `SSLContext` protocol to `TLSv1.3`, update cipher suite list
- **C#/.NET:** Set `ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | SecurityProtocolType.Tls13`
- **Python:** Set `ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)` with appropriate minimum version
- **Node.js:** Set `tls.DEFAULT_MIN_VERSION = 'TLSv1.2'`

## Step 3: Validate Code-Managed Fixes

1. **Terraform:** `terraform validate` and `terraform plan` (if credentials available)
2. **Kubernetes:** `kubectl apply --dry-run=client -f {manifest}`
3. **Nginx:** `nginx -t -c {path}` (if nginx is available)
4. **Application config:** Build and run tests to ensure TLS changes don't break connectivity
5. **Helm:** `helm template {chart}` to render and verify

## Step 4: Document Infrastructure-Only Items

For findings that cannot be fixed in code, produce a remediation plan using `templates/remediation-plan.md`. This plan should be actionable by the customer's infrastructure/ops team.

## Step 5: Create PR

For code-manageable fixes: create a PR using the standard flow.

Branch name: `remediation/server/{short-description}`
Commit message: `fix(infra): remediate {finding type} in {IaC file / config file}`

For infrastructure-only items: include the remediation plan as a file in the PR (e.g., `docs/server-remediation-plan.md`), or attach it as a PR comment if creating a code-only PR doesn't make sense.
