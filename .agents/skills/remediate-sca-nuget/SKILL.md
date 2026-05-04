---
name: remediate-sca-nuget
description: >
  Remediate SCA vulnerabilities in C#/.NET projects using NuGet. Handles
  PackageReference upgrades in .csproj files, multi-project solutions,
  Central Package Management, and build validation. Use when given Snyk
  SCA findings for a .NET/C# repository.
---

# SCA Remediation — NuGet (.NET / C#)

## Environment Constraints

- **No external internet access.** All packages resolve through internal Artifactory NuGet feed.
- **No scanner CLI available.** Validation is build/test based.
- `nuget.config` must be configured with the internal Artifactory NuGet source.

## Step 1: Understand the Project Structure

1. Find the solution file (`.sln`) — lists all projects
2. Identify package reference style:
   - Modern: `<PackageReference>` in `.csproj` files
   - Legacy: `packages.config` files (less common in modern .NET)
3. Check for **Central Package Management** (CPM): look for `Directory.Packages.props` at the solution root
   - If CPM is used: versions are managed centrally in `Directory.Packages.props`, and `.csproj` files only list `<PackageReference Include="..." />` without version
4. Check for `Directory.Build.props` — may contain shared version properties

## Step 2: Analyze the Findings

For each finding:
1. Read `package`, `current_version`, `fix_version`, `dependency_path`
2. Determine if **direct** (listed in `.csproj`) or **transitive** (pulled in by another package)
3. For transitive deps: identify the direct dependency that brings it in
4. Note which `.csproj` file(s) reference the package (may be multiple in a solution)

## Step 3: Implement Fixes

### Direct dependency — Standard PackageReference
Find the `<PackageReference>` in the `.csproj` and update the version:
```xml
<!-- Before -->
<PackageReference Include="Newtonsoft.Json" Version="12.0.3" />
<!-- After -->
<PackageReference Include="Newtonsoft.Json" Version="13.0.3" />
```

If the same package appears in **multiple `.csproj` files** in the solution, update all of them.

### Direct dependency — Central Package Management
Update the version in `Directory.Packages.props`:
```xml
<ItemGroup>
  <PackageVersion Include="Newtonsoft.Json" Version="13.0.3" />
</ItemGroup>
```

### Transitive dependency override
For .NET 6+, add a direct `<PackageReference>` for the transitive package to pin it:
```xml
<PackageReference Include="System.Text.Json" Version="{fix_version}" />
```

Alternatively, if using CPM, add it to `Directory.Packages.props` with the `VersionOverride` attribute on consuming projects if needed.

### Resolve dependencies
```bash
dotnet restore
```

If it fails because the version doesn't exist in the internal NuGet feed: **skip this finding**, document as blocked.

## Step 4: Validate

Follow the `vuln-validation` skill, plus:

1. **Build:** `dotnet build` — must succeed with no errors
2. **Tests:** `dotnet test` — run all test projects in the solution
   - Distinguish pre-existing failures from upgrade-caused failures
3. **Check for version conflicts:** Look for NU1605 (downgrade) or NU1608 (version mismatch) warnings in build output
4. **Verify resolved version:** `dotnet list package --include-transitive | grep {package}` — confirm fix version

## Step 5: Create PR

Use the SCA PR body template from `templates/pr-body-sca.md`.

Branch name: `remediation/sca/{short-description}`
Commit message: `fix(deps): upgrade {package} from {old} to {new} to address {N} CVEs`
