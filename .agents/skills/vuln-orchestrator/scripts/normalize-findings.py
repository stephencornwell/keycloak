#!/usr/bin/env python3
"""
Normalize vulnerability scanner exports into a unified JSON format.

Supports:
  - Snyk SCA (--snyk-sca): JSON from `snyk test --all-projects --json`
  - Snyk SAST/Code (--snyk-sast): JSON from `snyk code test --json` or SARIF
  - Tenable (--tenable): JSON from Tenable Exports API or CSV export
  - Aqua/Trivy (--aqua): JSON from `trivy image --format json`
  - Bright (--bright): JSON from Bright DAST scan export

Output: A JSON array of normalized findings with a unified schema.

Usage:
  python normalize-findings.py \
    --snyk-sca snyk-sca.json \
    --snyk-sast snyk-code.json \
    --aqua trivy-results.json \
    --bright bright-scan.json \
    --output normalized.json
"""

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path


def make_id(*parts):
    """Generate a deterministic finding ID from key fields."""
    raw = "|".join(str(p) for p in parts if p)
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Snyk SCA
# ---------------------------------------------------------------------------
def parse_snyk_sca(path: Path) -> list[dict]:
    data = json.loads(path.read_text())

    # snyk test --all-projects --json returns an array for multi-project
    projects = data if isinstance(data, list) else [data]

    findings = []
    for project in projects:
        for vuln in project.get("vulnerabilities", []):
            fix_versions = vuln.get("fixedIn", [])
            fix_version = fix_versions[0] if fix_versions else None
            dep_path = vuln.get("from", [])

            findings.append({
                "id": f"snyk-sca-{make_id(vuln.get('id'), vuln.get('packageName'), vuln.get('version'))}",
                "source_tool": "snyk",
                "source_id": vuln.get("id", ""),
                "category": "SCA",
                "severity": (vuln.get("severity", "medium")).upper(),
                "cve": next((i for i in vuln.get("identifiers", {}).get("CVE", [])), None),
                "cwe": next((f"CWE-{i}" for i in vuln.get("identifiers", {}).get("CWE", [])), None),
                "title": vuln.get("title", ""),
                "description": vuln.get("description", "")[:500],
                "package": vuln.get("packageName"),
                "current_version": vuln.get("version"),
                "fix_version": fix_version,
                "dependency_path": dep_path,
                "affected_file": project.get("displayTargetFile", ""),
                "affected_line": None,
                "rule_id": vuln.get("id"),
                "remediation_guidance": vuln.get("remediation", {}).get("advice", ""),
                "exploitability": vuln.get("exploit", "unknown"),
                "root_cause_key": f"SCA:{vuln.get('packageName')}:{vuln.get('version')}->{fix_version}",
            })
    return findings


# ---------------------------------------------------------------------------
# Snyk SAST / Code
# ---------------------------------------------------------------------------
def parse_snyk_sast(path: Path) -> list[dict]:
    data = json.loads(path.read_text())

    # Handle SARIF format
    if "$schema" in data or "runs" in data:
        return _parse_sarif(data, source_tool="snyk")

    # Handle Snyk Code JSON format
    findings = []
    runs = data.get("runs", [data]) if "runs" not in data else data["runs"]
    for run in runs:
        for result in run.get("results", []):
            locations = result.get("locations", [])
            first_loc = locations[0] if locations else {}
            phys = first_loc.get("physicalLocation", {})
            artifact = phys.get("artifactLocation", {}).get("uri", "")
            region = phys.get("region", {})
            line = region.get("startLine")

            findings.append({
                "id": f"snyk-sast-{make_id(result.get('ruleId'), artifact, line)}",
                "source_tool": "snyk",
                "source_id": result.get("ruleId", ""),
                "category": "SAST",
                "severity": _sarif_level_to_severity(result.get("level", "warning")),
                "cve": None,
                "cwe": _extract_cwe_from_tags(result.get("properties", {}).get("tags", [])),
                "title": result.get("message", {}).get("text", "")[:200],
                "description": result.get("message", {}).get("text", "")[:500],
                "package": None,
                "current_version": None,
                "fix_version": None,
                "dependency_path": [],
                "affected_file": artifact,
                "affected_line": line,
                "rule_id": result.get("ruleId"),
                "remediation_guidance": "",
                "exploitability": "unknown",
                "root_cause_key": f"SAST:{result.get('ruleId')}:{artifact}",
            })
    return findings


def _parse_sarif(data: dict, source_tool: str) -> list[dict]:
    findings = []
    for run in data.get("runs", []):
        for result in run.get("results", []):
            locations = result.get("locations", [])
            first_loc = locations[0] if locations else {}
            phys = first_loc.get("physicalLocation", {})
            artifact = phys.get("artifactLocation", {}).get("uri", "")
            line = phys.get("region", {}).get("startLine")

            findings.append({
                "id": f"{source_tool}-sast-{make_id(result.get('ruleId'), artifact, line)}",
                "source_tool": source_tool,
                "source_id": result.get("ruleId", ""),
                "category": "SAST",
                "severity": _sarif_level_to_severity(result.get("level", "warning")),
                "cve": None,
                "cwe": _extract_cwe_from_tags(result.get("properties", {}).get("tags", [])),
                "title": result.get("message", {}).get("text", "")[:200],
                "description": result.get("message", {}).get("text", "")[:500],
                "package": None,
                "current_version": None,
                "fix_version": None,
                "dependency_path": [],
                "affected_file": artifact,
                "affected_line": line,
                "rule_id": result.get("ruleId"),
                "remediation_guidance": "",
                "exploitability": "unknown",
                "root_cause_key": f"SAST:{result.get('ruleId')}:{artifact}",
            })
    return findings


def _sarif_level_to_severity(level: str) -> str:
    return {"error": "HIGH", "warning": "MEDIUM", "note": "LOW"}.get(level, "MEDIUM")


def _extract_cwe_from_tags(tags: list) -> str | None:
    for tag in tags:
        if tag.startswith("CWE-"):
            return tag
    return None


# ---------------------------------------------------------------------------
# Tenable
# ---------------------------------------------------------------------------
def parse_tenable(path: Path) -> list[dict]:
    text = path.read_text()

    # Try JSON first
    try:
        data = json.loads(text)
        return _parse_tenable_json(data)
    except json.JSONDecodeError:
        pass

    # Fall back to CSV
    reader = csv.DictReader(io.StringIO(text))
    return _parse_tenable_csv(reader)


def _parse_tenable_json(data: dict) -> list[dict]:
    vulns = data if isinstance(data, list) else data.get("vulnerabilities", data.get("findings", []))
    findings = []
    for vuln in vulns:
        plugin = vuln.get("plugin", {})
        asset = vuln.get("asset", {})
        severity_val = vuln.get("severity", plugin.get("severity", 0))
        severity_map = {0: "LOW", 1: "LOW", 2: "MEDIUM", 3: "HIGH", 4: "CRITICAL"}
        severity = severity_map.get(severity_val, "MEDIUM") if isinstance(severity_val, int) else str(severity_val).upper()

        cve_list = plugin.get("cve", vuln.get("cve", []))
        if isinstance(cve_list, str):
            cve_list = [cve_list]

        pid = str(plugin.get("id", vuln.get("plugin_id", "")))
        hostname = asset.get("hostname", vuln.get("hostname", ""))

        findings.append({
            "id": f"tenable-{make_id(pid, hostname, cve_list[0] if cve_list else '')}",
            "source_tool": "tenable",
            "source_id": pid,
            "category": "SERVER",
            "severity": severity,
            "cve": cve_list[0] if cve_list else None,
            "cwe": None,
            "title": plugin.get("name", vuln.get("plugin_name", "")),
            "description": plugin.get("description", vuln.get("description", ""))[:500],
            "package": None,
            "current_version": None,
            "fix_version": None,
            "dependency_path": [],
            "affected_file": hostname,
            "affected_line": None,
            "rule_id": pid,
            "remediation_guidance": plugin.get("solution", vuln.get("solution", "")),
            "exploitability": "unknown",
            "root_cause_key": f"SERVER:{pid}:{plugin.get('solution', vuln.get('solution', ''))[:50]}",
        })
    return findings


def _parse_tenable_csv(reader: csv.DictReader) -> list[dict]:
    findings = []
    for row in reader:
        severity_raw = row.get("Risk", row.get("Severity", "Medium"))
        severity = severity_raw.upper() if severity_raw else "MEDIUM"
        pid = row.get("Plugin ID", row.get("plugin_id", ""))
        host = row.get("Host", row.get("hostname", ""))
        cve = row.get("CVE", row.get("cve", None))

        findings.append({
            "id": f"tenable-{make_id(pid, host, cve)}",
            "source_tool": "tenable",
            "source_id": pid,
            "category": "SERVER",
            "severity": severity,
            "cve": cve if cve else None,
            "cwe": None,
            "title": row.get("Name", row.get("Plugin Name", "")),
            "description": row.get("Synopsis", row.get("Description", ""))[:500],
            "package": None,
            "current_version": None,
            "fix_version": None,
            "dependency_path": [],
            "affected_file": host,
            "affected_line": None,
            "rule_id": pid,
            "remediation_guidance": row.get("Solution", ""),
            "exploitability": "unknown",
            "root_cause_key": f"SERVER:{pid}:{row.get('Solution', '')[:50]}",
        })
    return findings


# ---------------------------------------------------------------------------
# Aqua / Trivy
# ---------------------------------------------------------------------------
def parse_aqua(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    findings = []

    results = data.get("Results", [])
    for result in results:
        target = result.get("Target", "")
        target_type = result.get("Type", "")

        for vuln in result.get("Vulnerabilities", []):
            findings.append({
                "id": f"aqua-{make_id(vuln.get('VulnerabilityID'), vuln.get('PkgName'), target)}",
                "source_tool": "aqua",
                "source_id": vuln.get("VulnerabilityID", ""),
                "category": "CONTAINER",
                "severity": (vuln.get("Severity", "MEDIUM")).upper(),
                "cve": vuln.get("VulnerabilityID"),
                "cwe": None,
                "title": vuln.get("Title", vuln.get("VulnerabilityID", "")),
                "description": vuln.get("Description", "")[:500],
                "package": vuln.get("PkgName"),
                "current_version": vuln.get("InstalledVersion"),
                "fix_version": vuln.get("FixedVersion"),
                "dependency_path": [],
                "affected_file": target,
                "affected_line": None,
                "rule_id": vuln.get("VulnerabilityID"),
                "remediation_guidance": f"Upgrade {vuln.get('PkgName')} to {vuln.get('FixedVersion')}" if vuln.get("FixedVersion") else "",
                "exploitability": "unknown",
                "root_cause_key": f"CONTAINER:{target}:{vuln.get('PkgName')}:{vuln.get('InstalledVersion')}->{vuln.get('FixedVersion')}",
            })
    return findings


# ---------------------------------------------------------------------------
# Bright (DAST)
# ---------------------------------------------------------------------------
def parse_bright(path: Path) -> list[dict]:
    data = json.loads(path.read_text())

    # Bright JSON export may be an array of issues or have an "issues" key
    issues = data if isinstance(data, list) else data.get("issues", data.get("findings", data.get("vulnerabilities", [])))
    findings = []

    for issue in issues:
        severity_raw = issue.get("severity", issue.get("risk", "Medium"))
        severity = severity_raw.upper() if isinstance(severity_raw, str) else "MEDIUM"

        endpoint = issue.get("url", issue.get("endpoint", issue.get("request", {}).get("url", "")))
        method = issue.get("method", issue.get("request", {}).get("method", ""))
        cwe = issue.get("cwe", issue.get("weakness", None))
        if cwe and not str(cwe).startswith("CWE-"):
            cwe = f"CWE-{cwe}"

        findings.append({
            "id": f"bright-{make_id(issue.get('id', issue.get('name', '')), endpoint, method)}",
            "source_tool": "bright",
            "source_id": str(issue.get("id", "")),
            "category": "DAST",
            "severity": severity,
            "cve": None,
            "cwe": cwe,
            "title": issue.get("name", issue.get("title", "")),
            "description": issue.get("description", issue.get("details", ""))[:500],
            "package": None,
            "current_version": None,
            "fix_version": None,
            "dependency_path": [],
            "affected_file": f"{method} {endpoint}",
            "affected_line": None,
            "rule_id": issue.get("name", issue.get("type", "")),
            "remediation_guidance": issue.get("remediation", issue.get("remedy", issue.get("fix", ""))),
            "exploitability": "mature",  # DAST findings are confirmed exploitable by definition
            "root_cause_key": f"DAST:{cwe}:{endpoint}",
        })
    return findings


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def deduplicate(findings: list[dict]) -> list[dict]:
    """Remove duplicates where the same CVE + package appears from multiple tools."""
    seen = {}
    deduped = []
    for f in findings:
        dedup_key = f"{f['cve']}:{f['package']}:{f['current_version']}" if f["cve"] and f["package"] else f["id"]
        if dedup_key not in seen:
            seen[dedup_key] = f
            deduped.append(f)
        else:
            # Keep higher severity, note both sources
            existing = seen[dedup_key]
            sev_order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
            if sev_order.get(f["severity"], 0) > sev_order.get(existing["severity"], 0):
                existing["severity"] = f["severity"]
            existing["description"] += f"\n[Also reported by {f['source_tool']}]"
    return deduped


def main():
    parser = argparse.ArgumentParser(description="Normalize vulnerability scanner exports")
    parser.add_argument("--snyk-sca", type=Path, help="Snyk SCA JSON export")
    parser.add_argument("--snyk-sast", type=Path, help="Snyk Code/SAST JSON or SARIF export")
    parser.add_argument("--tenable", type=Path, help="Tenable JSON or CSV export")
    parser.add_argument("--aqua", type=Path, help="Aqua/Trivy JSON export")
    parser.add_argument("--bright", type=Path, help="Bright DAST JSON export")
    parser.add_argument("--output", type=Path, default=Path("normalized-findings.json"), help="Output path")
    args = parser.parse_args()

    all_findings = []

    parsers = {
        "snyk_sca": (args.snyk_sca, parse_snyk_sca),
        "snyk_sast": (args.snyk_sast, parse_snyk_sast),
        "tenable": (args.tenable, parse_tenable),
        "aqua": (args.aqua, parse_aqua),
        "bright": (args.bright, parse_bright),
    }

    for name, (path, parse_fn) in parsers.items():
        if path and path.exists():
            try:
                findings = parse_fn(path)
                print(f"[+] Parsed {len(findings)} findings from {name}: {path}")
                all_findings.extend(findings)
            except Exception as e:
                print(f"[!] Error parsing {name} ({path}): {e}", file=sys.stderr)

    if not all_findings:
        print("[!] No findings parsed from any input file.", file=sys.stderr)
        sys.exit(1)

    deduped = deduplicate(all_findings)
    print(f"[+] Total: {len(all_findings)} raw -> {len(deduped)} after dedup")

    args.output.write_text(json.dumps(deduped, indent=2))
    print(f"[+] Written to {args.output}")

    # Print summary
    from collections import Counter
    cats = Counter(f["category"] for f in deduped)
    sevs = Counter(f["severity"] for f in deduped)
    print(f"\nBy category: {dict(cats)}")
    print(f"By severity: {dict(sevs)}")


if __name__ == "__main__":
    main()
