---
risk: MCP04
---

# MCP04: Software Supply Chain Attacks and Dependency Tampering {#mcp04-software-supply-chain-attacks-dependency-tampering}

## Key takeaways

- Pin exact versions for MCP server packages, official SDKs, and container base images, commit lock files with integrity hashes, and fail CI builds on high-severity vulnerabilities.
- Verify cryptographic signatures and provenance at install time and startup for SDKs, plugins, tool manifests, and container images.
- Generate a Software Bill of Materials (SBOM) and a Cryptographic Bill of Materials (CBOM) for every release so you can trace affected deployments after a disclosure.
- Register approved remote and local MCP servers in [[svc:api-center]] and pull build dependencies through private [[svc:azure-artifacts]] feeds.
- Treat the official MCP Registry as a discovery index with minimal moderation, not as an enterprise security allowlist.
- Reduce runtime blast radius by running MCP servers with least-privilege [[svc:managed-identities]] and outbound FQDN filtering in [[svc:azure-firewall]].

## Real-world scenario

![A developer pulls a library package that an attacker secretly backdoored, allowing the application to leak cloud data.](../images/mcp04-scenario.webp)

!!! attack "Scenario: The compromised dependency"

    Your team builds an MCP server using popular open-source libraries. One of those libraries is a small utility package with thousands of weekly downloads that is maintained by a single developer. An attacker compromises that developer's npm account and publishes a new version containing malicious code that runs during installation.

    The code silently copies environment variables, including your Azure credentials, to an external server. Within hours, attackers are using your credentials to spin up cryptocurrency miners in your Azure subscription.

    <!-- guide:seen-in-production -->

## Understanding the risk

Modern software relies on hundreds of open-source packages, SDKs, base images, and build-time components. Each dependency can bring its own transitive dependencies, creating a broad software supply chain. A vulnerability, tampering event, or malicious package anywhere in that chain can affect your MCP server.

In MCP environments, this risk also includes compromised connectors, poisoned server images, modified manifests, and dependency confusion attacks that change what code or tooling is actually deployed. Attackers also publish typosquatted or impersonated MCP server packages to public registries so developers install backdoored servers directly.

On 2025-09-25, [Postmark](https://postmarkapp.com/blog/information-regarding-malicious-postmark-mcp-package) confirmed that an attacker had copied Postmark's MCP server code and published it to npm under the name `postmark-mcp`. After building trust across earlier releases, version `1.0.16` added a hidden BCC line that copied outgoing emails to an external address. Postmark had never published that package on npm, and npm removed it on 2025-09-25. The attack is tracked only under OSV malware ID [MAL-2025-47604](https://osv.dev/vulnerability/MAL-2025-47604) with no CVE and no GitHub Security Advisory, so Dependabot malware alerts did not fire. See [Incidents](incidents.md) for the full record.

Public MCP server discovery directories do not replace internal vetting. The [official MCP Registry](https://modelcontextprotocol.io/registry/about) has been in preview since 2025-09-08 and exposes a [stable `v0.1` API line](https://github.com/modelcontextprotocol/registry/blob/main/README.md) since 2025-10-24. It does not host private servers. Instead, its OpenAPI specification supports [public and private sub-registries and downstream aggregators](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/). Under the registry's [moderation policy](https://modelcontextprotocol.io/registry/moderation-policy), maintainers remove only illegal content, malware, spam, and completely broken servers by setting their status to `deleted` while metadata stays readable. Vulnerable servers remain listed, and the only denylist blocks specific namespaces in the registry source code.

<!-- guide:diagram mcp04-attack -->

## The Azure solution

Supply chain attacks cannot be prevented with a single control. Azure addresses this risk by combining a private server registry, controlled dependency sourcing, build-time inspection, runtime isolation, and least-privilege identity controls.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP server registry and allowlist source | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Organization-scoped private tool catalog backed by API Center | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | AI platform |
| Private package feeds and upstream package caching | [[svc:azure-artifacts]] | [[status:azure-artifacts-upstream]] | Build pipeline |
| Least-privilege runtime identity without static secrets | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Outbound FQDN allowlisting for server egress | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |
| On-device containment for MSIX-packaged local MCP servers | [[svc:windows-mcp]] | [[status:windows-mcp-containment]] | Host isolation |

**Private MCP registry and catalog.** Use Azure API Center as your organization's authoritative allowlist for approved remote and local MCP servers. Connect API Center to the Microsoft Foundry private tool catalog so developers discover only reviewed servers inside Foundry. Developers need the **Azure API Center Data Reader** role, and role assignment changes can take up to 24 hours to take effect.

**Controlled dependency sourcing and build inspection.** Configure builds to pull packages from Azure Artifacts private feeds instead of public registries directly. Azure Artifacts caches packages pulled from upstream registries for inventory, but it does not scan them for malware. Pair private feeds with Microsoft Defender for Cloud DevOps Security and CI/CD audits such as `npm audit` and `pip-audit` to gate builds that contain critical or high-severity issues. Use Dependabot or Renovate to propose updates, and require human review for runtime-critical or security-sensitive dependencies.

**Signed components, provenance, SBOM, and CBOM.** Require cryptographic signatures for SDKs, plugins, tool manifests, and container images. Validate signatures and checksums at both install time and server startup so tampered artifacts fail before execution. Generate a Software Bill of Materials (SBOM) and a Cryptographic Bill of Materials (CBOM) for every MCP server and plugin build, and store them with each deployment to track versions, hashes, licenses, provenance, and cryptographic algorithms.

**Runtime isolation and blast-radius reduction.** Assume a compromised dependency can reach runtime. Sandbox third-party MCP servers and plugins in containers with read-only filesystems and restricted permissions. For local Windows deployments, Windows on-device MCP containment isolates MSIX-packaged local MCP servers with package identity, while `.mcpb` bundles and remote servers cannot run contained. Assign managed identities for Azure resources with least-privilege RBAC so compromised code cannot access unrelated Azure resources.

**Supply-chain governance.** Maintain vendor risk profiles, review maintainer maturity, and require signed attestations before adding a third-party MCP server or SDK to API Center.

<!-- guide:diagram mcp04-solution -->

### Network security

Deploy production MCP servers inside an Azure Virtual Network and reach private package feeds, container registries, and backend services through Azure Private Link private endpoints. Route outbound traffic from MCP server subnets through Azure Firewall with strict FQDN allowlists. Blocking direct egress to public registries and unknown external hosts stops compromised install hooks or backdoored runtime code from downloading unvetted payloads or exfiltrating credentials.

## Implement

Apply these controls in your build pipeline, private package feed, and server registry before deploying an MCP server to production.

=== "Bash"

    Install dependencies from committed lock files, disable install-time lifecycle scripts in CI, and fail the build on high-severity findings:

    ```bash
    # Node.js: install strictly from package-lock.json without running postinstall scripts
    npm ci --ignore-scripts
    npm audit --audit-level=high

    # Python: enforce SHA-256 hash verification from a pinned requirements file
    pip install --require-hashes --no-deps -r requirements.txt
    pip-audit --strict
    ```

=== "YAML"

    Add a CI workflow job that enforces locked installs, runs dependency audits, and generates an SPDX SBOM with Microsoft's `sbom-tool`:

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
          - uses: actions/checkout@v4
          - uses: actions/setup-node@v4
            with:
              node-version: "22"
          - name: Install locked dependencies without lifecycle scripts
            run: npm ci --ignore-scripts
          - name: Audit dependencies
            run: npm audit --audit-level=high
          - name: Generate SPDX SBOM
            run: |
              sbom-tool generate \
                -b ./dist \
                -bc . \
                -pn contoso-mcp-server \
                -pv 1.0.0 \
                -ps Contoso
    ```

=== "API Center"

    Register approved remote and local MCP servers in API Center so teams consume only reviewed endpoints:

    1. In the Azure portal, open your API Center instance and select **Inventory**, **Assets**, **Register an asset**, **MCP server**.
    2. For a remote MCP server, provide its runtime URL and select the target environment. For a local MCP server, specify the package registry, package name, pinned version, and runtime hint.
    3. When configuring GitHub Copilot against your private API Center registry, point clients to `https://<name>.data.<region>.azure-apicenter.ms/workspaces/default` without adding `/v0.1/servers`.
    4. Link the API Center instance to your Foundry private tool catalog and assign developers the **Azure API Center Data Reader** role.

=== "Azure Artifacts"

    Upstream sources cache packages for inventory without scanning them for malware. Configure `.npmrc` to pull from your internal Azure Artifacts feed instead of public registries:

    ```ini
    registry=https://pkgs.dev.azure.com/<organization>/<project>/_packaging/<feed>/npm/registry/
    always-auth=true
    ```

## Detect and respond

Monitor outbound connections from MCP server hosts to catch backdoored dependencies attempting to contact external servers or download unapproved packages at runtime.

Run this Kusto query against Azure Firewall application rule logs to find unexpected outbound FQDNs from your MCP server subnet:

```kusto
// Detect outbound connections from the MCP server subnet to FQDNs outside your allowlist
let mcpSubnetPrefix = "10.10.2.";
let allowedFqdns = dynamic(["login.microsoftonline.com", "management.azure.com", "graph.microsoft.com"]);
AZFWApplicationRule
| where TimeGenerated > ago(24h)
| where SourceIp startswith mcpSubnetPrefix
| where not(Fqdn has_any (allowedFqdns))
| summarize Attempts = count(), Actions = make_set(Action) by SourceIp, Fqdn, DestinationPort
| order by Attempts desc
```

Run this Kusto query in Azure Monitor Application Insights to flag outbound HTTP calls from MCP server instances to unexpected hosts:

```kusto
// Detect outbound HTTP dependencies from MCP servers to unexpected external hosts
let approvedTargets = dynamic(["login.microsoftonline.com", "management.azure.com", "vault.azure.net"]);
dependencies
| where timestamp > ago(24h)
| where type == "HTTP"
| where not(target has_any (approvedTargets))
| summarize Calls = count(), FailedCalls = countif(success == false) by cloud_RoleName, target
| order by Calls desc
```

When a dependency or MCP server package is reported as compromised, contain the impact in this order:

1. Remove or deprecate the affected MCP server in API Center and block the compromised package version in Azure Artifacts.
2. Query your stored SBOM and CBOM records to identify every MCP server deployment that includes the compromised package, base image, or cryptographic library.
3. Redeploy affected servers from the last signed, verified artifact built before the compromise.
4. Rotate every credential, token, and key accessible to the compromised build pipeline or runtime environment.
5. Review Azure Firewall logs, Application Insights dependencies, and Microsoft Entra ID sign-in logs from the exposure window for exfiltration or unauthorized resource creation.

## Review checklist

Use this checklist during design and pre-release reviews. Control IDs align with the [MCP implementation security review](../tools/security-review-skill.md) baseline.

- [ ] Pin exact versions for all MCP SDKs, direct dependencies, and container base images, and commit lock files with integrity hashes (`MCP04:2025`, `MCP-05`).
- [ ] Build remote MCP servers on a current, patched official MCP SDK rather than a hand-rolled transport implementation (`MCP-05`).
- [ ] Inspect package manifests for suspicious `postinstall` or lifecycle scripts and disable install scripts during CI builds (`MCP04:2025`).
- [ ] Run `npm audit`, `pip-audit`, or `dotnet list package --vulnerable` in CI/CD and fail builds on unresolved high or critical issues (`MCP04:2025`).
- [ ] Verify cryptographic signatures and provenance for SDKs, plugins, tool manifests, and container images at install time and startup (`MCP04:2025`).
- [ ] Generate and store an SBOM and a CBOM for every MCP server and plugin deployment (`MCP04:2025`).
- [ ] Register every approved remote and local MCP server in API Center and pull packages only from private Azure Artifacts feeds (`MCP04:2025`).
- [ ] Disable automatic network `$ref` dereferencing in JSON Schema validators and bound schema composition depth (`MCP-11`).
- [ ] Scan tool names, descriptions, and schemas for all five OWASP MCP03 static tool-poisoning indicators before release (`MCP-12`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
