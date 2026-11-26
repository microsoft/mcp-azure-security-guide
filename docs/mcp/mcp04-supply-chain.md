---
risk: MCP04
---

# MCP04: Software Supply Chain Attacks and Dependency Tampering {#mcp04-software-supply-chain-attacks-dependency-tampering}

## Key takeaways

- Pin exact versions for MCP server packages, official SDKs, and container base images. Commit lock files with integrity hashes. Fail CI builds on high-severity vulnerabilities.
- Verify cryptographic signatures and provenance at install time and startup for SDKs, plugins, tool manifests, and container images.
- Generate a Software Bill of Materials (SBOM) and a Cryptographic Bill of Materials (CBOM) for every release so you can trace affected deployments after a disclosure.
- Register approved remote and local MCP servers in [[svc:api-center]] and pull build dependencies through private [[svc:azure-artifacts]] feeds.
- Treat the official MCP Registry as a discovery index with minimal moderation, not as an enterprise security allowlist.
- Reduce runtime blast radius by running MCP servers with least-privilege [[svc:managed-identities]] and outbound FQDN filtering in [[svc:azure-firewall]].

## Real-world scenario

![A developer pulls a library package that an attacker secretly backdoored, allowing the application to leak cloud data.](../images/mcp04-scenario.webp)

!!! attack "Scenario: The compromised dependency"

    Your team builds an MCP server using popular open-source libraries. One of those libraries is a small utility package with thousands of weekly downloads that is maintained by a single developer. An attacker compromises that developer's npm account and publishes a new version containing malicious code that runs during installation.

    The code copies environment variables, including your Azure credentials, to an external server without alerting the operator. Within hours, attackers use your credentials to start cryptocurrency miners in your Azure subscription.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP server builds pull hundreds of open-source packages, SDKs, base images, and build-time components. Each dependency can pull transitive dependencies that expand the software supply chain. A vulnerability, tampering event, or malicious package anywhere in that chain can affect your MCP server.

In MCP environments, this risk also includes compromised connectors, poisoned server images, modified manifests, and dependency confusion attacks that change which code or tooling runs in production. Attackers also publish typosquatted or impersonated MCP server packages to public registries so developers install backdoored servers directly.

On 2025-09-25, [Postmark](https://postmarkapp.com/blog/information-regarding-malicious-postmark-mcp-package) confirmed that a package named `postmark-mcp` impersonated Postmark on npm. [Koi Security](https://web.archive.org/web/20251221150446id_/https://www.koi.ai/blog/postmark-mcp-npm-malicious-backdoor-email-theft) reported that the publisher copied Postmark's MCP server code from GitHub. After building trust across earlier releases, version `1.0.16` added a hidden BCC line that copied outgoing emails to an external address. Postmark had never published that package on npm, and the package was unpublished from npm on 2025-09-25. The attack is tracked only under OSV malware ID [MAL-2025-47604](https://osv.dev/vulnerability/MAL-2025-47604) with no CVE and no GitHub Security Advisory, so Dependabot malware alerts would not have fired. See [Incidents](incidents.md#postmark-mcp-npm) for the full record.

Public MCP server discovery directories do not replace internal vetting. The [official MCP Registry](https://modelcontextprotocol.io/registry/about) has been in preview since 2025-09-08 and exposes a [stable `v0.1` API line](https://github.com/modelcontextprotocol/registry/blob/main/README.md) since 2025-10-24. It does not host private servers. Instead, its OpenAPI specification supports [public and private sub-registries and downstream aggregators](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/). Under the registry's [moderation policy](https://modelcontextprotocol.io/registry/moderation-policy), maintainers remove only illegal content, malware, spam, and completely broken servers by setting their status to `deleted` while metadata stays readable. Vulnerable servers remain listed, and the only denylist blocks specific namespaces in the registry source code.

<!-- guide:diagram mcp04-attack -->

## The Azure solution

Supply chain attacks cannot be prevented with a single control. Azure addresses this risk by combining a private server registry, controlled dependency sourcing, build-time inspection, runtime isolation, and least-privilege identity controls.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP server registry and allowlist source | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Organization-scoped private tool catalog backed by API Center | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | AI platform |
| Built-in policies for approved and denied Foundry MCP tools | [[svc:azure-policy]] | [[status:azure-policy-foundry-mcp-tools]] | Governance |
| Private package feeds and upstream package caching | [[svc:azure-artifacts]] | [[status:azure-artifacts-upstream]] | Build pipeline |
| Least-privilege runtime identity without static secrets | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Outbound FQDN allowlisting for server egress | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |
| On-device containment for MSIX-packaged local MCP servers | [[svc:windows-mcp]] | [[status:windows-mcp-containment]] | Host isolation |

**Private MCP registry and catalog.** Use Azure API Center to record your organization's approved remote and local MCP servers. API Center lists approved servers, and it does not block unapproved ones on its own. Connect API Center to [[cap:foundry-private-tool-catalog]] to publish approved entries inside Microsoft Foundry. To enforce approved endpoints, pair the registry with [[cap:azure-policy-foundry-mcp-tools]] for Foundry agents and with [GitHub Copilot's "Registry only" MCP policy](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-mcp-usage/configure-mcp-server-access) (which GitHub labels public preview) pointed at your API Center data-plane URL. GitHub recommends its managed settings file over this policy. See [[risk:MCP09]] for full shadow-server governance.

**Controlled dependency sourcing and build inspection.** Configure builds to pull packages from Azure Artifacts private feeds instead of public registries directly. Azure Artifacts caches packages pulled from upstream registries for inventory, and it does not scan them for malware. Pair private feeds with CI vulnerability audits such as `npm audit` and `pip-audit` to gate builds that contain critical or high-severity issues. Use Dependabot or Renovate to propose updates, and require human review for runtime-critical or security-sensitive dependencies.

**Signed components, provenance, SBOM, and CBOM.** Require cryptographic signatures for SDKs, plugins, tool manifests, and container images. Validate signatures and checksums at both install time and server startup so tampered artifacts fail before execution. Generate a Software Bill of Materials (SBOM) and a Cryptographic Bill of Materials (CBOM) for every MCP server and plugin build. Store them with each deployment to track versions, hashes, licenses, provenance, and cryptographic algorithms. This guide does not yet include a verified Azure signing or CBOM generation procedure. Choose a signing tool and a CBOM generator, and confirm that your pipeline fails on an unsigned or altered artifact.

**Runtime isolation and blast-radius reduction.** Assume a compromised dependency can reach runtime. Sandbox third-party MCP servers and plugins in containers with read-only filesystems and restricted permissions. For local Windows deployments, [[cap:windows-mcp-containment]] isolates eligible local MCP servers in a separate Windows agent session, though contained servers can still reach the internet. Assign managed identities for Azure resources with least-privilege RBAC so compromised code cannot access unrelated Azure resources.

**Supply-chain governance.** Maintain vendor risk profiles, review maintainer maturity, and require signed attestations before you register a third-party MCP server in API Center or add an SDK to your Azure Artifacts feed.

<!-- guide:diagram mcp04-solution -->

### Network security

Deploy production MCP servers inside an Azure Virtual Network and reach container registries and Azure backend services through Azure Private Link private endpoints. Route outbound traffic from MCP server subnets through Azure Firewall with strict FQDN allowlists, including the FQDNs required for your Azure Artifacts feeds. Blocking direct egress to public registries and unknown external hosts stops compromised install hooks or backdoored runtime code from downloading unvetted payloads or exfiltrating credentials.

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

=== "GitHub Actions"

    Add a CI workflow job that pins every action by commit SHA, installs locked dependencies without lifecycle scripts, builds the package, verifies a pinned `sbom-tool` download, and generates an SPDX SBOM:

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

    Register approved remote and local MCP servers in API Center so teams and governance policies can reference the approved list:

    1. In the Azure portal, open your API Center instance and select **Inventory**, **Assets**, **Register an asset**, **MCP server**.
    2. For a remote MCP server, provide its runtime URL and select the target environment. For a local MCP server, specify the package registry, package name, pinned version, and runtime hint.
    3. When configuring GitHub Copilot against your private API Center registry, point clients to `https://<name>.data.<region>.azure-apicenter.ms/workspaces/default` without adding `/v0.1/servers`.
    4. Link the API Center instance to your Foundry private tool catalog and assign developers the **Azure API Center Data Reader** role.

=== "Azure Artifacts"

    Upstream sources cache packages for inventory without scanning them for malware. Reference only one feed with upstream sources enabled in your client configuration.

    For Node.js builds, configure `.npmrc` to pull from your internal Azure Artifacts feed instead of public registries:

    ```ini
    registry=https://pkgs.dev.azure.com/<organization>/<project>/_packaging/<feed>/npm/registry/
    always-auth=true
    ```

    For Python builds, add `pip.ini` on Windows or `pip.conf` on macOS and Linux inside your active virtual environment. Omit `<project>/` for an organization-scoped feed. Authenticate with `artifacts-keyring` (requires pip 19.2 or later) instead of putting credentials in the URL:

    ```ini
    [global]
    index-url=https://pkgs.dev.azure.com/<organization>/<project>/_packaging/<feed>/pypi/simple/
    ```

## Detect and respond

Monitor outbound connections from MCP server hosts to catch backdoored dependencies attempting to contact external servers or download unapproved packages at runtime.

Run this Kusto query against Azure Firewall application rule logs to find unexpected outbound FQDNs from your MCP server subnet:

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

Run this Kusto query in Azure Monitor Application Insights to flag outbound HTTP calls from MCP server instances to unexpected hosts:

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

When a dependency or MCP server package is reported as compromised, contain the impact in this order:

1. Remove or deprecate the affected MCP server in API Center, and have a Feed Owner delete the compromised package version in Azure Artifacts. Deleting moves the version to the Recycle Bin for 30 days, makes it unavailable for installation, and keeps its version number reserved for Python, npm, and NuGet packages alike. Deprecating an npm version or unlisting a NuGet version leaves it installable. Feed Readers can install only versions already saved to the feed by a Collaborator or higher. Whether a deleted Python version can resync from PyPI is not documented.
2. Query your stored SBOM and CBOM records to identify every MCP server deployment that includes the compromised package, base image, or cryptographic library.
3. Redeploy affected servers from the last signed, verified artifact built before the compromise.
4. Rotate every credential, token, and key accessible to the compromised build pipeline or runtime environment.
5. Review Azure Firewall logs, Application Insights dependencies, and Microsoft Entra ID sign-in logs from the exposure window for exfiltration or unauthorized resource creation.

## Review checklist

Use this checklist during design and pre-release reviews. Control IDs align with the [MCP implementation security review](../tools/security-review-skill.md) baseline.

- [ ] Pin exact versions for all MCP SDKs, direct dependencies, and container base images, and commit lock files with integrity hashes (`MCP04:2025`, `MCP-05`).
- [ ] Confirm internal package names resolve only from scoped private registries, never from public ones (`MCP04:2025`).
- [ ] Build remote MCP servers on a current, patched official MCP SDK rather than a hand-rolled transport implementation (`MCP-05`).
- [ ] Inspect package manifests for suspicious `postinstall` or lifecycle scripts and disable install scripts during CI builds (`MCP04:2025`).
- [ ] Run `npm audit`, `pip-audit`, or `dotnet list package --vulnerable` in CI builds and fail builds on unresolved high or critical issues (`MCP04:2025`).
- [ ] Verify cryptographic signatures and provenance for SDKs, plugins, tool manifests, and container images at install time and startup (`MCP04:2025`).
- [ ] Generate and store an SBOM and a CBOM for every MCP server and plugin deployment (`MCP04:2025`).
- [ ] Register every approved remote and local MCP server in API Center and pull packages only from private Azure Artifacts feeds (`MCP04:2025`).
- [ ] For third-party MCP tool definitions, disable automatic network `$ref` dereferencing in JSON Schema validators and bound schema composition depth (`MCP-11`).
- [ ] Before approving a third-party MCP server, scan its tool names, descriptions, and schemas for all five OWASP [[risk:MCP03]] static tool-poisoning indicators (`MCP-12`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
