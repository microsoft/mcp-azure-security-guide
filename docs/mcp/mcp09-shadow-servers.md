---
risk: MCP09
---

# MCP09: Shadow MCP Servers

## Key takeaways

- Catalog every approved remote and local MCP server in [[svc:api-center]] so teams have one authoritative allowlist source.
- Assign [[cap:azure-policy-foundry-mcp-tools]] together with custom deny rules that require approval tags.
- Deny public network access on MCP hosts by default, and restrict MCP deployments to approved virtual networks.
- Run weekly [[svc:resource-graph]] discovery queries and pair them with Azure Resource Manager inventory checks for Azure API Management MCP APIs and Azure Functions MCP triggers, which Resource Graph cannot see.
- Review [[svc:defender-for-cloud]] MCP recommendations, and limit GitHub Copilot users to approved MCP servers with an enterprise allowlist instead of leaving MCP access unrestricted.

## Real-world scenario

![Sketch of a developer's patched, monitored official MCP server beside a forgotten, cobwebbed test server with a feature flag left on. A hacker pulls data out through the forgotten shadow server.](../images/mcp09-scenario.webp)

!!! attack "Scenario: The demo that never left"

    The data science team needs to demo an AI agent at a conference next week. Under time pressure, they deploy an MCP server to Azure Container Apps with minimal configuration: no authentication, public internet access, and an admin password of `conference123`. The demo goes well, everyone moves on to other projects, and the server is forgotten.

    Three months later, an external researcher doing internet scans finds this server, gains access, and discovers it has database credentials for internal systems. The temporary demo server has been exposing the company's infrastructure for months.

    <!-- guide:seen-in-production -->

## Understanding the risk

A shadow MCP server runs without an owner, a security review, or an inventory entry, and attackers can call its tools directly. Teams deploy these servers for demos or experiments, connect them to sensitive data and tools, and forget to tear them down. Unlike a forgotten file share, a forgotten MCP server exposes executable operations.

Shadow MCP risk covers three deployment patterns:

- **Internet-exposed deployments.** Teams leave demo, test, or hackathon MCP servers running on public endpoints without authentication or network controls.
- **Unapproved internal servers.** MCP servers run inside corporate subscriptions or virtual networks without an owner, a security review, or an entry in the central catalog.
- **Client-connected external servers.** Developer workstations or AI hosts connect to unvetted public servers from community catalogs or package registries. The official MCP Registry is in preview, and its API has kept a stable v0.1 line since 2025-10-24. Public and private sub-registries build on its OpenAPI specification. Its moderation removes only illegal content, malware, spam, and broken servers, so vulnerable servers stay listed. Treat public listings as unvetted until your team reviews them.

<!-- guide:diagram mcp09-attack -->

## The Azure solution

Stopping shadow MCP servers requires governance before deployment, continuous discovery across subscriptions, and network controls that limit exposure when governance fails.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP server inventory and allowlist source | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Private tool catalog for Foundry developers | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | Governance |
| Built-in policies for approved or denied Foundry MCP endpoints | [[svc:azure-policy]] | [[status:azure-policy-foundry-mcp-tools]] | Deployment |
| Custom deny rules for approval tags and insecure MCP settings | [[svc:azure-policy]] | [[status:azure-policy-deny]] | Deployment |
| Recurring discovery across Container Apps, App Service, and session pools | [[svc:resource-graph]] | [[status:resource-graph-mcp-discovery]] | Discovery |
| AI agent discovery, posture, and MCP recommendations | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Security posture |
| Egress FQDN filtering for approved endpoints | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |

<!-- guide:diagram mcp09-solution -->

### Catalog approved servers in API Center

Use [[svc:api-center]] as the central inventory for every approved remote and local MCP server, including its owner, risk classification, and security review date. You can integrate that inventory with [[svc:foundry]] so developers discover approved tools in one catalog:

- [[cap:api-center-mcp-registry]]
- [[cap:foundry-private-tool-catalog]]

API Center catalogs approved servers, but it does not block clients from calling unregistered endpoints on its own. Pair the catalog with client allowlist policies and CI/CD registration gates so unreviewed servers cannot reach production.

!!! warning "Tenant allow-all settings live in clients, not Azure"

    No Azure or Microsoft Foundry documentation defines a tenant-wide allow-all setting for MCP servers. For GitHub Copilot, define your enterprise allowlist in `managed-settings.json`, which GitHub recommends as the generally available control. Use one GitHub method, not both. When you define an allowlist, GitHub recommends setting the public-preview **Restrict MCP access to registry servers** policy to **Allow all** so the allowlist stays the single source of truth. Keep the allowlist entries in step with the servers you approve in API Center. In Visual Studio Code, `chat.mcp.access` supports `all`, `registry`, or `none`, and a policy setting of `none` overrides `allowedMcpServers`.

### Enforce deployment standards and lifecycle ownership

Use [[svc:azure-policy]] to block known MCP deployment patterns and to limit which MCP endpoints Foundry agents can call:

- [[cap:azure-policy-foundry-mcp-tools]]
- [[cap:azure-policy-deny]]

Require mandatory tags (`mcp-server-approved`, `owner`, `security-review-date`) on compute resources. Deny rules return HTTP 403 before the resource provider processes a non-compliant deployment and flag existing non-compliant resources.

Publish an acceptable-use policy that requires security sign-off before any MCP server connects to internal data, and support it with developer education and onboarding documentation. Provide developers with secure-by-default deployment templates that enable Microsoft Entra ID authentication, team-bound service identities, logging, and rate limits, plus sanctioned sandbox subscriptions for experiments. Alert on new deployments that lack the required approval tags so security teams can assign an accountable owner and start a review or shutdown process.

### Discover existing shadow servers

Combine [[svc:defender-for-cloud]] with [[svc:resource-graph]] to find ungoverned MCP workloads across subscriptions:

- [[cap:defender-ai-agent-posture]]
- [[cap:defender-mcp-allowed-tools]]: Medium severity, `"Foundry Agent's MCP tool should be configured with allowed tools list (Preview)"`.
- [[cap:defender-mcp-human-in-the-loop]]: High severity, `"Foundry AI Agent with Indirect prompt Injection risk should require human in the loop control for MCP tool actions (Preview)"`.
- [[cap:resource-graph-mcp-discovery]]

Defender for Cloud also sends AI threat protection alerts to [[svc:defender-xdr]] through [[cap:defender-ai-threat-protection]], and [[cap:defender-foundry-agent-threat-protection]] covers Foundry AI agents separately.

### Network security

Network controls contain exposure even when a team bypasses governance:

- Deny public network access on MCP hosts by default.
- Require MCP server deployments to join only approved virtual networks, with Azure Private Link private endpoints for backend data stores.
- Route outbound agent and client traffic through [[cap:azure-firewall-fqdn]] so hosts reach only approved MCP server domains.
- Separate development, demo, and staging virtual networks and credentials from production so a forgotten demo cannot reach production databases.

## Implement

Use these configurations to enforce approved MCP endpoints, block untagged deployments, and inventory existing servers.

=== "Built-in Azure Policy"

    Assign the two built-in Azure Policy definitions for Microsoft Foundry agents and toolboxes:

    - `e7352ad2-6c86-4a07-9573-47f67b557ba8`: restricts Foundry agents and toolboxes to approved tool types, MCP endpoints, and MCP connectors (`Audit`, `Deny`, or `Disabled`).
    - `7740c22b-07ef-4bac-9f5a-e38d188f80b7`: blocks denied tools and MCP endpoints (`Audit`, `Deny`, or `Disabled`).

    !!! warning "Configure approvedToolTypes carefully"

        Do not add `mcp` to `approvedToolTypes`, or every MCP server passes the check. Because `approvedToolTypes` defaults to empty, list every non-MCP tool type your agents need so those tools remain compliant.

    Pass URL patterns in `approvedMcpEndpoints` when assigning policy `e7352ad2-6c86-4a07-9573-47f67b557ba8`:

    ```json
    {
      "effect": {
        "value": "Deny"
      },
      "approvedMcpEndpoints": {
        "value": [
          "https://mcp.contoso.com/*"
        ]
      },
      "approvedToolTypes": {
        "value": [
          "code_interpreter",
          "file_search"
        ]
      }
    }
    ```

=== "Custom Azure Policy"

    This custom Azure Policy rule blocks Azure Container Apps deployments whose container image name contains `mcp` unless the resource carries the `mcp-server-approved=true` tag. Matching on image names is a heuristic that a renamed image bypasses, so pair it with private-network policies and registry gates.

    ```json
    {
      "mode": "All",
      "policyRule": {
        "if": {
          "allOf": [
            {
              "field": "type",
              "equals": "Microsoft.App/containerApps"
            },
            {
              "count": {
                "field": "Microsoft.App/containerApps/template.containers[*]",
                "where": {
                  "field": "Microsoft.App/containerApps/template.containers[*].image",
                  "like": "*mcp*"
                }
              },
              "greater": 0
            },
            {
              "field": "tags['mcp-server-approved']",
              "notEquals": "true"
            }
          ]
        },
        "then": {
          "effect": "deny"
        }
      }
    }
    ```

    The next rule covers [[cap:container-apps-dynamic-sessions-mcp]]. It denies pools that enable MCP without disabling the default pool API key:

    ```json
    {
      "mode": "All",
      "policyRule": {
        "if": {
          "allOf": [
            {
              "field": "type",
              "equals": "Microsoft.App/sessionPools"
            },
            {
              "field": "Microsoft.App/sessionPools/mcpServerSettings.isMcpServerEnabled",
              "equals": "true"
            },
            {
              "field": "Microsoft.App/sessionPools/mcpServerSettings.isMcpServerApiKeyDisabled",
              "notEquals": "true"
            }
          ]
        },
        "then": {
          "effect": "deny"
        }
      }
    }
    ```

    Azure Policy also exposes aliases for `Microsoft.ApiManagement/service/apis/type` (value `mcp`) and `Microsoft.Web/sites/aiIntegration.mcp.servers[*]`. No policy aliases exist for `Microsoft.ApiManagement/aigateways` or Azure Functions MCP bindings.

=== "Kusto"

    Run these Azure Resource Graph queries across all subscriptions to find MCP-related deployments.

    Find Container Apps running images whose names include `mcp` without an approval tag:

    ```kusto
    resources
    | where type =~ 'microsoft.app/containerapps'
    | mv-expand container = properties.template.containers
    | extend image = tostring(container.image)
    | where image matches regex @'(?i)mcp'
    | extend approved = tostring(tags['mcp-server-approved'])
    | where approved != 'true'
    | project subscriptionId, resourceGroup, name, image, approved
    ```

    Find App Service apps with built-in MCP servers configured:

    ```kusto
    resources
    | where type =~ 'microsoft.web/sites'
    | where isnotempty(properties.aiIntegration.mcp.servers)
    | project subscriptionId, resourceGroup, name, servers = properties.aiIntegration.mcp.servers
    ```

    Find Container Apps dynamic sessions pools with MCP enabled while the default API key remains active:

    ```kusto
    resources
    | where type =~ 'microsoft.app/sessionpools'
    | where tobool(properties.mcpServerSettings.isMcpServerEnabled) == true
    | where tobool(properties.mcpServerSettings.isMcpServerApiKeyDisabled) != true
    | project subscriptionId, resourceGroup, name
    ```

    !!! warning "Resource Graph discovery limits"

        Azure Resource Graph cannot discover Azure API Management child MCP APIs (`microsoft.apimanagement/service/apis` is unsupported) or Azure Functions MCP triggers (`microsoft.web/sites/functions` is unsupported). Inventory those resources by enforcing mandatory tags or running scheduled Azure Resource Manager list calls against your subscriptions.

=== "API Center and clients"

    1. Open your API Center instance in the Azure portal and select **Inventory**, **Assets**, **Register an asset**, and **MCP server**.
    2. For a remote MCP server, enter the runtime URL, environment, owner, and review metadata. For a local MCP server, record the package registry, package name, version, and runtime hint. You can also sync servers from API Management or Git repositories.
    3. Point GitHub Copilot to your API Center registry URL without appending `/v0.1/servers`:

        ```text
        https://<api-center-name>.data.<region>.azure-apicenter.ms/workspaces/default
        ```

    4. List the servers you approved in API Center under `allowedMcpServers` in your enterprise's `managed-settings.json`, matching by `serverUrl` or `serverCommand`, so GitHub Copilot clients block every other server. Set **Restrict MCP access to registry servers** to **Allow all** when you use an allowlist. If you use GitHub's public-preview **Restrict MCP access to registry servers** policy instead, set it to **Registry only** with the URL from step 3 and define no allowlist. Note that **Registry only** blocks Copilot connectors and is not GitHub's recommended control. In Visual Studio Code, set `chat.mcp.access` to `registry` to allow only connected registry servers, or to `none` to disable MCP support.

## Detect and respond

### Detection

Run weekly automated discovery scans across subscriptions and alert on drift:

- Schedule the Resource Graph queries above to detect new Container Apps, App Service MCP configurations, and dynamic sessions pools that lack `mcp-server-approved=true` or `owner` tags.
- Query tagged Azure Functions apps (`tags['mcp'] =~ 'true'`) and run scheduled Azure Resource Manager list scripts against API Management services and Function Apps to close the Resource Graph blind spot.
- Alert when your external attack surface scans find endpoints at `/mcp`, `/agent/tools`, or `/context`, and review new Defender for Cloud MCP recommendations.

Use this tag-convention query to list Azure Functions apps tagged as MCP servers:

```kusto
resources
| where type =~ 'microsoft.web/sites' and kind contains 'functionapp'
| where tags['mcp'] =~ 'true'
| project subscriptionId, resourceGroup, name, owner = tostring(tags['owner'])
```

### Response

When you find an unapproved or forgotten MCP server, follow this containment sequence:

1. **Contain network access first.** Block public ingress or apply a deny network security group rule before deleting the service so active attackers lose access without erasing evidence.
2. **Preserve forensic state.** Export the resource configuration, container image digest, environment variables, and diagnostic logs to an isolated investigation store.
3. **Revoke and rotate reachable credentials.** Disable any managed identities, service principals, API keys, or database passwords the shadow server could access, and inspect audit logs for unauthorized reads or writes.
4. **Decommission or onboard.** Delete forgotten demos and unapproved deployments. If the team has a valid business need, redeploy from an approved template with Entra ID authentication, private networking, mandatory tags, and an API Center registration. Track remediation metrics, such as time to detect and time to decommission shadow servers, in your threat-hunting reviews.

## Review checklist

Verify these controls before approving an MCP deployment or during periodic shadow-server audits. Control identifiers match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Register every MCP server in API Center with an accountable owner, risk classification, and security review date (`MCP09:2025`).
- [ ] Confirm that network and external attack surface scans find no undocumented MCP endpoints or exposed non-standard ports (`MCP09:2025`).
- [ ] Isolate development, demo, and staging MCP servers from production virtual networks with separate credentials (`MCP09:2025`).
- [ ] Authenticate every remote MCP server request with Microsoft Entra ID and enforce server-side authorization with no anonymous production endpoints (`MCP-01`).
- [ ] Build remote MCP servers from approved templates using an official MCP SDK (`MCP-05`).
- [ ] On 2026-07-28 servers, check that the `MCP-Protocol-Version` and `Mcp-Method` headers on every request, and `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, match the JSON-RPC body (`MCP-06`).
- [ ] Assign Azure Policy deny rules for approval tags, private networking, and approved Microsoft Foundry MCP endpoints (`MCP09:2025`).
- [ ] Schedule weekly Resource Graph queries and Azure Resource Manager inventory checks across Container Apps, App Service, session pools, API Management, and Functions (`MCP09:2025`).
- [ ] Enforce client-side allowlists, such as GitHub Copilot `managed-settings.json` and Visual Studio Code `chat.mcp.access`, to restrict developers to approved MCP servers (`MCP09:2025`).
- [ ] Bind OAuth client credentials to the `issuer` of the authorization server that issued them, and never reuse them with another authorization server (`MCP-08`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
