---
risk: MCP09
---

# MCP09: Shadow MCP Servers

## Key takeaways

- Catalog every approved remote and local MCP server in [[svc:api-center]] so teams have one authoritative allowlist source.
- Assign the built-in [[svc:azure-policy]] definitions for approved and denied Microsoft Foundry MCP endpoints alongside custom deny rules for mandatory approval tags.
- Deny public endpoints on Azure Container Apps and Azure Kubernetes Service by default, and restrict MCP deployments to approved virtual networks.
- Run weekly [[svc:resource-graph]] discovery queries and pair them with Azure Resource Manager inventory checks for Azure API Management and Azure Functions, which Resource Graph cannot inspect directly.
- Review [[svc:defender-for-cloud]] MCP recommendations and disable client allow-all settings such as GitHub Copilot's **Allow all** registry mode.

## Real-world scenario

![An unauthenticated demo MCP server running on a public Container App exposes an internal database to an internet scanner.](../images/mcp09-scenario.webp)

!!! attack "Scenario: The forgotten demo"

    The data science team needs to demo an AI agent at a conference next week. Under time pressure, they spin up an Azure Container App running an MCP server with minimal configuration: no authentication, public internet access, and an admin password of `conference123`. The demo goes well, everyone moves on to other projects, and the server is forgotten.

    Three months later, an external researcher doing internet scans finds this server, gains access, and discovers it has database credentials for internal systems. The temporary demo server has been exposing the company's infrastructure for months.

    <!-- guide:seen-in-production -->

## Understanding the risk

Shadow IT has always been a security challenge, and shadow MCP servers add direct tool execution. Teams deploy them quickly without security review, connect them to sensitive data and tools, and forget to tear them down. Unlike a forgotten file share, a forgotten MCP server is an active service that attackers can invoke directly.

Shadow MCP risk covers three deployment patterns:

- **Internet-exposed deployments.** Demo, test, or hackathon MCP servers left running on public endpoints without authentication or network controls.
- **Unapproved internal servers.** MCP servers running inside corporate subscriptions or virtual networks without an owner, a security review, or an entry in the central catalog.
- **Client-connected external servers.** Developer workstations or AI hosts connecting to unvetted public servers from community catalogs or package registries. The official MCP Registry is in preview on a stable v0.1 API line since 2025-10-24, uses public and private sub-registries, and applies minimal moderation that removes only illegal content, malware, spam, and broken servers. Vulnerable servers stay listed, so treat public listings as unvetted until your team reviews them.

<!-- guide:diagram mcp09-attack -->

## The Azure solution

Stopping shadow MCP servers requires governance before deployment, continuous discovery across subscriptions, and network containment as a backstop.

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

    No Azure or Microsoft Foundry documentation defines a tenant-wide allow-all setting for MCP servers. The **Restrict MCP access to registry servers** setting (**Allow all** or **Registry only**) belongs to GitHub Copilot, and Visual Studio Code enforces local client restrictions with `chat.mcp.access`. Configure those client controls to point to your API Center registry rather than allowing arbitrary endpoints.

### Enforce deployment standards and lifecycle ownership

Enforce deployment-time governance with [[svc:azure-policy]] so unapproved MCP servers cannot deploy:

- [[cap:azure-policy-foundry-mcp-tools]]
- [[cap:azure-policy-deny]]

Require mandatory tags (`mcp-server-approved`, `owner`, `security-review-date`) on compute resources. Deny rules return HTTP 403 before the resource provider processes a non-compliant deployment and flag existing non-compliant resources.

Provide developers with secure-by-default deployment templates that enable Microsoft Entra ID authentication, logging, and rate limits, plus sanctioned sandbox subscriptions for experiments. Trigger automated compliance workflows with Azure Logic Apps on new deployments so untagged resources generate alerts, assign an accountable owner, and start a review or shutdown process.

### Discover existing shadow servers

Combine [[svc:defender-for-cloud]] with [[svc:resource-graph]] to find ungoverned MCP workloads across subscriptions:

- [[cap:defender-ai-agent-posture]]
- [[cap:defender-mcp-allowed-tools]] (Medium severity, `"Foundry Agent's MCP tool should be configured with allowed tools list (Preview)"`).
- [[cap:defender-mcp-human-in-the-loop]] (High severity, `"Foundry AI Agent with Indirect prompt Injection risk should require human in the loop control for MCP tool actions (Preview)"`).
- [[cap:defender-ai-threat-protection]] Alerts forward to [[svc:defender-xdr]]. [[cap:defender-foundry-agent-threat-protection]] covers Foundry AI agents separately.
- [[cap:resource-graph-mcp-discovery]]

### Network security

Network controls contain exposure even when a team bypasses governance:

- Use Azure Policy to deny public endpoints on Azure Container Apps and Azure Kubernetes Service by default.
- Require MCP server deployments to join approved virtual networks only, with Azure Private Link private endpoints for backend data stores.
- Route outbound agent and client traffic through [[svc:azure-firewall]] ([[cap:azure-firewall-fqdn]]) so hosts can reach only approved MCP server domains.
- Separate development, demo, and staging virtual networks and credentials from production so a forgotten demo cannot reach production databases.

## Implement

Use these configurations to enforce approved MCP endpoints, block untagged deployments, and inventory existing servers.

=== "Built-in Foundry policy"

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

=== "Custom deny policy"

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

    You can also deny Azure Container Apps dynamic sessions pools that enable MCP without disabling the default pool API key ([[status:container-apps-dynamic-sessions-mcp]]):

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

=== "Resource Graph"

    Run these Azure Resource Graph queries across all subscriptions to find MCP-related deployments.

    Find Container Apps running images whose names include `mcp` without an approval tag:

    ```kusto
    resources
    | where type =~ 'microsoft.app/containerapps'
    | mv-expand container = properties.template.containers
    | extend image = tostring(container.image)
    | where image matches regex @'(?i)mcp'
    | extend approved = tostring(tags['mcp-server-approved'])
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

    4. In GitHub Copilot organization settings, set **Restrict MCP access to registry servers** to **Registry only** (or enforce `managed-settings.json` and Visual Studio Code `chat.mcp.access`) so developer clients reject unregistered servers.

## Detect and respond

### Detection

Run weekly automated discovery scans across subscriptions and alert on drift:

- Schedule the Resource Graph queries above to detect new Container Apps, App Service MCP configurations, and dynamic sessions pools that lack `mcp-server-approved=true` or `owner` tags.
- Query tagged Azure Functions apps (`tags['mcp'] =~ 'true'`) and run scheduled Azure Resource Manager list scripts against API Management services and Function Apps to close the Resource Graph blind spot.
- Monitor Defender for Cloud for new MCP recommendations, unapproved public endpoints, and external attack surface findings on paths such as `/mcp`, `/agent/tools`, and `/context`.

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
4. **Decommission or onboard.** Delete forgotten demos and unapproved deployments. If the team has a valid business need, redeploy from an approved template with Entra ID authentication, private networking, mandatory tags, and an API Center registration.

## Review checklist

Verify these controls before approving an MCP deployment or during periodic shadow-server audits:

- [ ] Every MCP server is registered in API Center with an accountable owner, risk classification, and security review date (`MCP09:2025`).
- [ ] No undocumented MCP endpoints or exposed non-standard ports exist in network or external attack surface scans (`MCP09:2025`).
- [ ] Development, demo, and staging MCP servers are isolated from production virtual networks and use separate credentials (`MCP09:2025`).
- [ ] Every remote MCP server authenticates inbound requests with Microsoft Entra ID and enforces server-side authorization with no anonymous production endpoints (`MCP-01`).
- [ ] Remote MCP servers are built from approved templates using an official MCP SDK (`MCP-05`) and validate `Mcp-Method`, `Mcp-Name`, and `MCP-Protocol-Version` headers on 2026-07-28 servers (`MCP-06`).
- [ ] Azure Policy deny rules enforce approval tags, private networking, and approved Microsoft Foundry MCP endpoints.
- [ ] Weekly Resource Graph queries and Azure Resource Manager inventory checks cover Container Apps, App Service, session pools, API Management, and Functions.
- [ ] Client-side allowlists (such as GitHub Copilot **Registry only** mode and Visual Studio Code `chat.mcp.access`) restrict developers to approved registry entries, and OAuth clients bind credentials per issuer (`MCP-08`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
