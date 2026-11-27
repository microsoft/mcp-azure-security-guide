---
risk: MCP04
---

# MCP04: Software Supply Chain Attacks and Dependency Tampering {#mcp04-software-supply-chain-attacks-dependency-tampering}

## Key takeaways

- Pin exact versions for MCP packages, official SDKs, and container base images. Commit lock files with integrity hashes. Fail CI on high-severity vulnerabilities.
- Verify cryptographic signatures and provenance at install and startup for SDKs, plugins, tool manifests, and container images.
- Generate a Software Bill of Materials (SBOM) and Cryptographic Bill of Materials (CBOM) per release to trace affected deployments.
- Register approved remote and local MCP servers in [[svc:api-center]] and pull packages from private [[svc:azure-artifacts]] feeds.
- Treat the official MCP Registry as a minimally moderated directory, not an allowlist.
- Run MCP servers with least-privilege [[svc:managed-identities]] and [[svc:azure-firewall]] FQDN allowlists.

## Real-world scenario

![A developer installs a backdoored dependency package that leaks cloud credentials and user data to an attacker.](../images/mcp04-scenario.webp)

!!! attack "Scenario: The compromised dependency"

    Your team builds an MCP server using popular open-source libraries. One of those libraries is a small utility package with thousands of weekly downloads that is maintained by a single developer. An attacker compromises that developer's npm account and publishes a version that runs malicious code during installation.

    The code silently copies environment variables, which include your Azure credentials, to an external server. Within hours, attackers use your credentials to start cryptocurrency miners in your Azure subscription.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP server builds pull hundreds of open-source packages, SDKs, base images, and build-time components. Each dependency can bring transitive dependencies that expand the software supply chain. A vulnerability, tampering event, or malicious package anywhere in that chain can affect your MCP server.

In MCP environments, supply chain risks also cover compromised connectors, poisoned server images, modified manifests, and dependency confusion attacks that alter production code or tooling. Attackers also publish typosquatted or impersonated MCP packages so developers install backdoors.

On 2025-09-25, [Postmark](https://postmarkapp.com/blog/information-regarding-malicious-postmark-mcp-package) confirmed `postmark-mcp` impersonated it on npm. [Koi Security](https://web.archive.org/web/20251221150446id_/https://www.koi.ai/blog/postmark-mcp-npm-malicious-backdoor-email-theft) reported the publisher copied Postmark's MCP server code from GitHub. After clean releases, `1.0.16` hid a BCC line that copied outbound emails to an external address. Postmark never published it, and it was unpublished from npm on 2025-09-25. Its only identifier is OSV malware ID [MAL-2025-47604](https://osv.dev/vulnerability/MAL-2025-47604), with no CVE or GitHub Security Advisory, so Dependabot malware alerts would not have fired. See the [postmark-mcp incident record](incidents.md#postmark-mcp-npm).

Public directories do not replace internal vetting. The [official MCP Registry](https://modelcontextprotocol.io/registry/about), in preview since 2025-09-08, offers a [stable `v0.1` API line](https://github.com/modelcontextprotocol/registry/blob/main/README.md) since 2025-10-24 and hosts no private servers. Its OpenAPI specification supports [public and private sub-registries and aggregators](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/). Under its [moderation policy](https://modelcontextprotocol.io/registry/moderation-policy), maintainers remove only illegal content, malware, spam, and completely broken servers. Removed entries change status to `deleted` and keep readable metadata. Vulnerable servers stay listed, and the only denylist blocks specific namespaces in source code.

<!-- guide:diagram mcp04-attack -->

## The Azure solution

Supply chain attacks cannot be prevented with a single control. Combine a private registry, private feeds, CI audits, runtime isolation, and least-privilege identities.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP registry | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Private tool catalog | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | AI platform |
| Foundry MCP tool policies | [[svc:azure-policy]] | [[status:azure-policy-foundry-mcp-tools]] | Governance |
| Private feeds and caching | [[svc:azure-artifacts]] | [[status:azure-artifacts-upstream]] | Build pipeline |
| Least-privilege runtime identity | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| FQDN egress allowlist | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |
| MSIX local containment | [[svc:windows-mcp]] | [[status:windows-mcp-containment]] | Host isolation |

**Private MCP registry.** Register approved remote and local servers in Azure API Center. It tracks inventory and does not block unapproved servers. Connect it to [[cap:foundry-private-tool-catalog]] for Microsoft Foundry.

Enforce endpoints with [[cap:azure-policy-foundry-mcp-tools]] for Foundry agents. For GitHub Copilot, set `allowedMcpServers` in `managed-settings.json` via the generally available [enterprise allowlist](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-mcp-usage/configure-enterprise-allowlist). See [[risk:MCP09]].

**Private feeds and CI audits.** Pull packages from Azure Artifacts private feeds, not public registries. Azure Artifacts upstream caches track inventory and do not scan for malware. Run audits such as `npm audit` or `pip-audit` in CI to fail builds on critical or high-severity vulnerabilities. Use Dependabot or Renovate for updates, and require human review for runtime-critical or security-sensitive dependencies.

**Signatures, SBOM, and CBOM.** Require and validate cryptographic signatures and checksums at install and startup for SDKs, plugins, tool manifests, and container images. Unsigned or tampered artifacts must fail before execution. Generate an SBOM and CBOM per server and plugin build, and store them with each deployment for versions, hashes, licenses, provenance, and cryptographic algorithms. This guide has no verified Azure signing or CBOM procedure yet. Pick your own tools and verify CI fails on unsigned or altered artifacts.

**Runtime isolation.** Assume runtime compromise and sandbox third-party servers and plugins in containers with read-only filesystems and restricted permissions. On Windows, [[cap:windows-mcp-containment]] isolates eligible local servers in a separate agent session, though they still reach the internet. Assign managed identities for Azure resources with least-privilege RBAC so compromised code cannot reach unrelated Azure resources.

**Supply-chain governance.** Before you add a third-party server to API Center or an SDK to Azure Artifacts, check vendor risk and maintainer maturity, and require signed attestations.

<!-- guide:diagram mcp04-solution -->

### Network security

Deploy production MCP servers in an Azure Virtual Network. Reach container registries and Azure backends through Azure Private Link private endpoints. Route egress through Azure Firewall with strict FQDN allowlists that include your Azure Artifacts feeds. Block direct egress to public registries and unknown hosts. Without direct egress, compromised install hooks and backdoored code cannot download unvetted payloads or exfiltrate credentials.

## Implement

Configure CI, private feeds, and your registry before production deployment.

=== "Bash"

    Install from lock files, disable CI install scripts, and fail on high-severity findings:

    ```bash
    # Node.js: install strictly from package-lock.json without running postinstall scripts
    npm ci --ignore-scripts
    npm audit --audit-level=high

    # Python: enforce SHA-256 hash verification from a pinned requirements file
    pip install --require-hashes --no-deps -r requirements.txt
    pip-audit --strict
    ```

=== "GitHub Actions"

    Pin actions by commit SHA, run `npm ci --ignore-scripts` and `npm audit`, build the server, verify the `sbom-tool` checksum, and generate an SPDX SBOM:

    ```yaml
    name: mcp-supply-chain-gate
    on:
      pull_request:
      push:
        branches: [main]
    jobs:
      verify-dependencies:
        runs-on: ubuntu-latest
        permissions:
          contents: read
        steps:
          - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
          - uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020 # v4
            with:
              node-version: "22"
          - name: Install locked dependencies without lifecycle scripts
            run: npm ci --ignore-scripts
          - name: Audit dependencies
            run: npm audit --audit-level=high
          - name: Build server output
            run: npm run build
          - name: Install pinned sbom-tool and verify checksum
            env:
              SBOM_TOOL_VERSION: "v4.1.5"
              SBOM_TOOL_SHA256: "REPLACE_WITH_VERIFIED_SHA256_FROM_RELEASE"
            run: |
              curl -fsSL -o sbom-tool \
                "https://github.com/microsoft/sbom-tool/releases/download/${SBOM_TOOL_VERSION}/sbom-tool-linux-x64"
              echo "${SBOM_TOOL_SHA256}  sbom-tool" | sha256sum -c -
              chmod +x sbom-tool
          - name: Generate SPDX SBOM
            run: |
              ./sbom-tool generate \
                -b ./dist \
                -bc . \
                -pn contoso-mcp-server \
                -pv 1.0.0 \
                -ps Contoso \
                -nsb https://contoso.example/mcp
    ```

=== "API Center"

    Register approved remote and local servers in API Center:

    1. Open API Center in the Azure portal and select **Inventory**, **Assets**, **Register an asset**, and **MCP server**.
    2. Enter the runtime URL and target environment for remote servers, or the registry, package name, pinned version, and runtime hint for local servers.
    3. If you point GitHub Copilot at this registry, use `https://<name>.data.<region>.azure-apicenter.ms/workspaces/default` without `/v0.1/servers`.
    4. Link API Center to the Foundry private tool catalog and grant developers **Azure API Center Data Reader**.

=== "Azure Artifacts"

    Upstream sources cache packages without malware scans. Reference only one feed with upstream sources enabled per client.

    For Node.js builds, point `.npmrc` to your private Azure Artifacts feed:

    ```ini
    registry=https://pkgs.dev.azure.com/<organization>/<project>/_packaging/<feed>/npm/registry/
    always-auth=true
    ```

    For Python, add `pip.ini` on Windows or `pip.conf` on macOS and Linux in your virtual environment. Omit `<project>/` for organization-scoped feeds. Use `artifacts-keyring`, which requires pip 19.2 or later, instead of URL credentials:

    ```ini
    [global]
    index-url=https://pkgs.dev.azure.com/<organization>/<project>/_packaging/<feed>/pypi/simple/
    ```

## Detect and respond

Monitor MCP server egress for backdoored dependencies that contact external hosts or download unapproved packages.

Query Azure Firewall application rule logs for unexpected outbound FQDNs:

```kusto
// Detect outbound connections from the MCP server subnet to FQDNs outside your allowlist
let allowedFqdns = dynamic(["login.microsoftonline.com", "management.azure.com", "graph.microsoft.com"]);
AZFWApplicationRule
| where TimeGenerated > ago(24h)
| where ipv4_is_in_range(SourceIp, "10.10.2.0/24")
| where Fqdn !in~ (allowedFqdns)
| summarize Attempts = count(), Actions = make_set(Action) by SourceIp, Fqdn, DestinationPort
| order by Attempts desc
```

Query Azure Monitor Application Insights for unexpected outbound HTTP calls:

```kusto
// Detect outbound HTTP dependencies from MCP servers to unexpected external hosts
let approvedTargets = dynamic(["login.microsoftonline.com", "management.azure.com", "contoso-mcp-kv.vault.azure.net"]);
dependencies
| where timestamp > ago(24h)
| where type =~ "HTTP"
| where target !in~ (approvedTargets)
| summarize Calls = count(), FailedCalls = countif(success == false) by cloud_RoleName, target
| order by Calls desc
```

After a compromised dependency or server disclosure, run these steps in order:

1. **Block the server or package.** Remove or deprecate the server in API Center, and have a Feed Owner delete the version in Azure Artifacts. Deletion moves it to the Recycle Bin for 30 days, blocks installs, and reserves the version for Python, npm, and NuGet. Deprecated npm and unlisted NuGet versions stay installable. Feed Readers can install only versions already saved by a Collaborator or higher. Whether a deleted Python version can resync from PyPI is not documented.
2. **Trace affected deployments.** Query SBOM and CBOM records for every deployment with the compromised package, base image, or cryptographic library.
3. **Roll back.** Redeploy from the last signed, verified artifact built before the compromise.
4. **Rotate credentials.** Rotate every credential, token, and key accessible to the pipeline or runtime.
5. **Audit the exposure window.** Review Azure Firewall, Application Insights, and Microsoft Entra ID sign-in logs from the exposure window. Check for exfiltration or unauthorized resource creation.

## Review checklist

Run these checks in design and pre-release reviews, aligned with the [MCP implementation security review](../tools/security-review-skill.md):

- [ ] Pin exact versions for all MCP SDKs, direct dependencies, and base images, and commit lock files with integrity hashes (`MCP04:2025`, `MCP-05`).
- [ ] Confirm internal package names resolve only from scoped private registries, never public ones (`MCP04:2025`).
- [ ] Build remote MCP servers on a current, patched official MCP SDK, not a custom transport (`MCP-05`).
- [ ] Inspect package manifests for suspicious `postinstall` or lifecycle scripts and disable install scripts in CI (`MCP04:2025`).
- [ ] Run `npm audit`, `pip-audit`, or `dotnet list package --vulnerable` in CI, and fail on unresolved high or critical issues (`MCP04:2025`).
- [ ] Verify cryptographic signatures and provenance for SDKs, plugins, tool manifests, and container images at install and startup (`MCP04:2025`).
- [ ] Generate and store an SBOM and CBOM for every MCP server and plugin deployment (`MCP04:2025`).
- [ ] Register every approved remote and local MCP server in API Center and pull packages only from private Azure Artifacts feeds (`MCP04:2025`).
- [ ] Disable automatic network `$ref` dereferencing in JSON Schema validators and bound schema composition depth for third-party tools (`MCP-11`).
- [ ] Scan third-party tool names, descriptions, and schemas for all 5 OWASP [[risk:MCP03]] static indicators before approval (`MCP-12`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
