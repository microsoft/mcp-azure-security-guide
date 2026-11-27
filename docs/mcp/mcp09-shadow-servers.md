---
risk: MCP09
---

# MCP09: Shadow MCP Servers

## Key takeaways

- Catalog every approved remote and local MCP server in [[svc:api-center]] so teams have one allowlist source.
- Assign [[cap:azure-policy-foundry-mcp-tools]] alongside custom deny rules that require approval tags.
- Deny public network access on MCP server deployments by default, and restrict them to approved virtual networks.
- Run weekly [[svc:resource-graph]] discovery queries, plus Azure Resource Manager inventory checks for Azure API Management MCP APIs and Azure Functions MCP triggers that Resource Graph cannot list.
- Review [[svc:defender-for-cloud]] MCP recommendations, and restrict GitHub Copilot users to approved MCP servers with an enterprise allowlist.

## Real-world scenario

![A developer monitors a patched official MCP server while an attacker pulls data from a forgotten, cobwebbed test server with a feature flag left on.](../images/mcp09-scenario.webp)

!!! attack "Scenario: The demo that never left"

    The data science team needs to demo an AI agent at a conference next week. Under time pressure, they deploy an MCP server to Azure Container Apps with minimal configuration: no authentication, public internet access, and an admin password of `conference123`. The demo goes well, everyone moves on to other projects, and the server is forgotten.

    Three months later, an external researcher doing internet scans finds this server, gains access, and discovers it has database credentials for internal systems. The temporary demo server has been exposing the company's infrastructure for months.

    <!-- guide:seen-in-production -->

## Understanding the risk

A shadow MCP server runs without an owner, a security review, or an inventory entry. Attackers can call its tools directly. Teams deploy these MCP servers for demos or experiments, connect them to sensitive data and tools, and forget to tear them down. Unlike a forgotten file share, a forgotten MCP server exposes executable operations.

Shadow MCP risk covers three deployment patterns:

- **Internet-exposed deployments.** Teams leave demo, test, or hackathon MCP servers running on public endpoints without authentication or network controls.
- **Unapproved internal servers.** Teams run MCP servers inside corporate subscriptions or virtual networks without an owner, a security review, or a catalog entry.
- **Client-connected external servers.** Developer workstations or MCP hosts connect to unvetted public MCP servers from community catalogs or package registries.

The official MCP Registry is in preview, and its API has kept a stable v0.1 line since 2025-10-24. Public and private sub-registries build on its OpenAPI specification. Registry moderation removes only illegal content, malware, spam, and broken MCP servers, so vulnerable MCP servers stay listed. Treat public listings as unvetted until your team reviews them.

<!-- guide:diagram mcp09-attack -->

## The Azure solution

Stopping shadow MCP servers requires governance before deployment, continuous discovery across subscriptions, and network controls that limit exposure when governance fails.

| Control | Service | Status | Layer |
|---|---|---|---|
| Private MCP server inventory and allowlist source | [[svc:api-center]] | [[status:api-center-mcp-registry]] | Governance |
| Private tool catalog for Microsoft Foundry developers | [[svc:foundry]] | [[status:foundry-private-tool-catalog]] | Governance |
| Built-in policies for approved or denied Foundry MCP endpoints | [[svc:azure-policy]] | [[status:azure-policy-foundry-mcp-tools]] | Deployment |
| Custom deny rules for approval tags and insecure MCP settings | [[svc:azure-policy]] | [[status:azure-policy-deny]] | Deployment |
| Recurring discovery across Container Apps, Azure App Service, and session pools | [[svc:resource-graph]] | [[status:resource-graph-mcp-discovery]] | Discovery |
| AI agent discovery, posture, and MCP recommendations | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Security posture |
| Egress FQDN filtering for approved endpoints | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |

<!-- guide:diagram mcp09-solution -->

### Catalog approved servers in API Center

Record every approved remote and local MCP server in [[svc:api-center]] with its owner, risk classification, and security review date. Integrate that inventory with [[svc:foundry]] so developers discover approved tools in one catalog:

- [[cap:api-center-mcp-registry]]
- [[cap:foundry-private-tool-catalog]]

API Center catalogs approved MCP servers, but it cannot block MCP clients from calling unregistered endpoints. Pair the catalog with client allowlist policies and CI/CD registration gates so unreviewed MCP servers cannot reach production.

!!! warning "Tenant allow-all settings live in clients, not Azure"

    No Azure or Foundry documentation defines a tenant-wide allow-all setting for MCP servers. For GitHub Copilot, define your enterprise allowlist in `managed-settings.json`. GitHub recommends this generally available control over its public-preview registry policy. Use one GitHub method, not both. When you define an allowlist, GitHub recommends setting the public-preview **Restrict MCP access to registry servers** policy to **Allow all** so the allowlist stays the single source of truth. Keep the allowlist aligned with the MCP servers you approve in API Center. In Visual Studio Code, `chat.mcp.access` supports `all`, `registry`, or `none`, and a policy setting of `none` overrides `allowedMcpServers`.

### Enforce deployment standards and lifecycle ownership

Use [[svc:azure-policy]] to block known MCP deployment patterns and limit which MCP endpoints Foundry agents can call:

- [[cap:azure-policy-foundry-mcp-tools]]
- [[cap:azure-policy-deny]]

Require approval and ownership tags (`mcp-server-approved`, `owner`, `security-review-date`) on compute resources. Deny rules return HTTP 403 before the resource provider processes a non-compliant deployment. They also flag existing non-compliant resources.

Publish an acceptable-use policy that requires security sign-off before any MCP server connects to internal data, and back it with developer education and onboarding documentation. Give developers secure-by-default deployment templates with Microsoft Entra ID authentication, team-bound service identities, logging, and rate limits. Offer sanctioned sandbox subscriptions for experiments. Alert on new deployments that lack required approval tags so security teams can assign an owner and start a review or shutdown.

### Discover existing shadow servers

Combine [[svc:defender-for-cloud]] with [[svc:resource-graph]] to find ungoverned MCP workloads across subscriptions:

- [[cap:defender-ai-agent-posture]]
- [[cap:defender-mcp-allowed-tools]]: Medium severity, `"Foundry Agent's MCP tool should be configured with allowed tools list (Preview)"`.
- [[cap:defender-mcp-human-in-the-loop]]: High severity, `"Foundry AI Agent with Indirect prompt Injection risk should require human in the loop control for MCP tool actions (Preview)"`.
- [[cap:resource-graph-mcp-discovery]]

Defender for Cloud sends AI threat protection alerts to [[svc:defender-xdr]] through [[cap:defender-ai-threat-protection]]. For Foundry AI agents, [[cap:defender-foundry-agent-threat-protection]] provides separate threat protection.

### Network security

Network controls contain exposure even when a team bypasses governance:

- Deny public network access on MCP server deployments by default.
- Require MCP server deployments to join approved Azure Virtual Network instances, and connect backend data stores through Azure Private Link private endpoints.
- Route outbound agent and MCP client traffic through [[cap:azure-firewall-fqdn]] so clients reach only approved MCP server domains.
- Separate development, demo, and staging virtual networks and credentials from production so a forgotten demo cannot reach production databases.

## Implement

Use these configurations to enforce approved MCP endpoints, block untagged deployments, and inventory existing MCP servers.

=== "Built-in Azure Policy"

    Assign the two built-in Azure Policy definitions for Foundry agents and toolboxes:

    - `e7352ad2-6c86-4a07-9573-47f67b557ba8`: restricts Foundry agents and toolboxes to approved tool types, MCP endpoints, and MCP connectors (`Audit`, `Deny`, or `Disabled`).
    - `7740c22b-07ef-4bac-9f5a-e38d188f80b7`: blocks denied tools and MCP endpoints (`Audit`, `Deny`, or `Disabled`).

    !!! warning "Configure approvedToolTypes carefully"

        Do not add `mcp` to `approvedToolTypes`, or every MCP server passes the check. Because `approvedToolTypes` defaults to empty, list every non-MCP tool type your agents need so those tools remain compliant.

    When you assign policy `e7352ad2-6c86-4a07-9573-47f67b557ba8`, pass URL patterns in `approvedMcpEndpoints`:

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

    This custom Azure Policy rule blocks Container Apps deployments whose container image name contains `mcp` unless the resource has the `mcp-server-approved=true` tag. A renamed image bypasses image-name matching, so pair this rule with private-network policies and registry gates.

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

    For [[cap:container-apps-dynamic-sessions-mcp]], use this rule to deny session pools that enable MCP without disabling the default pool API key:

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

    Run these Azure Resource Graph queries across all subscriptions to find MCP deployments.

    Find untagged Container Apps whose container image name includes `mcp`:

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

    Find App Service apps that configure built-in MCP servers:

    ```kusto
    resources
    | where type =~ 'microsoft.web/sites'
    | where isnotempty(properties.aiIntegration.mcp.servers)
    | project subscriptionId, resourceGroup, name, servers = properties.aiIntegration.mcp.servers
    ```

    Find Container Apps dynamic sessions pools that enable MCP with the default API key active:

    ```kusto
    resources
    | where type =~ 'microsoft.app/sessionpools'
    | where tobool(properties.mcpServerSettings.isMcpServerEnabled) == true
    | where tobool(properties.mcpServerSettings.isMcpServerApiKeyDisabled) != true
    | project subscriptionId, resourceGroup, name
    ```

    !!! warning "Resource Graph discovery limits"

        Resource Graph cannot discover API Management child MCP APIs (`microsoft.apimanagement/service/apis` is unsupported) or Functions MCP triggers (`microsoft.web/sites/functions` is unsupported). Inventory those resources by requiring tags or running scheduled Azure Resource Manager list calls against your subscriptions.

=== "API Center and clients"

    1. Open your API Center instance in the Azure portal and select **Inventory**, **Assets**, **Register an asset**, and **MCP server**.
    2. For a remote MCP server, enter the runtime URL, environment, owner, and review metadata. For a local MCP server, record the package registry, package name, version, and runtime hint. You can also sync MCP servers from API Management or Git repositories.
    3. Point GitHub Copilot to your API Center registry URL without appending `/v0.1/servers`:

        ```text
        https://<api-center-name>.data.<region>.azure-apicenter.ms/workspaces/default
        ```

    4. In GitHub Copilot, list the MCP servers you approved in API Center under `allowedMcpServers` in your enterprise `managed-settings.json`, matching by `serverUrl` or `serverCommand`, so GitHub Copilot clients block every unlisted MCP server. When you use an allowlist, set **Restrict MCP access to registry servers** to **Allow all**. If you instead use GitHub's public-preview **Restrict MCP access to registry servers** policy, omit the allowlist and set the policy to **Registry only** with the URL from step 3. **Registry only** blocks Copilot connectors and is not GitHub's recommended control.
    5. In Visual Studio Code, set `chat.mcp.access` to `registry` to allow only connected registry servers, or set it to `none` to disable MCP support.

## Detect and respond

### Detection

Run weekly automated discovery scans across subscriptions and alert on drift:

- Schedule the Resource Graph queries above to detect new Container Apps, App Service MCP configurations, and dynamic sessions pools that lack `mcp-server-approved=true` or `owner` tags.
- Query tagged Function Apps (`tags['mcp'] =~ 'true'`) and run scheduled Azure Resource Manager list scripts against API Management services and Function Apps to cover what Resource Graph cannot list.
- Alert when external discovery scans find endpoints at `/mcp`, `/agent/tools`, or `/context`, and review new Defender for Cloud MCP recommendations.

Use this tag-convention query to list Function Apps tagged as MCP servers:

```kusto
resources
| where type =~ 'microsoft.web/sites' and kind contains 'functionapp'
| where tags['mcp'] =~ 'true'
| project subscriptionId, resourceGroup, name, owner = tostring(tags['owner'])
```

### Response

When you find an unapproved or forgotten MCP server, follow this containment sequence:

1. **Contain network access first.** Block public ingress or apply a deny network security group rule before you delete the service. That cuts off active attackers without erasing evidence.
2. **Preserve forensic state.** Export the resource configuration, container image digest, environment variables, and diagnostic logs to an isolated investigation store.
3. **Revoke and rotate reachable credentials.** Disable managed identities and service principals the shadow MCP server could use, rotate reachable API keys and database passwords, and inspect audit logs for unauthorized reads or writes.
4. **Decommission or onboard.** Delete forgotten demos and unapproved deployments. If the team has a valid business need, redeploy from an approved template with Entra ID authentication, private networking, required tags, and an API Center registration. Track time to detect and time to decommission shadow MCP servers in your threat-hunting reviews.

## Review checklist

Verify these controls before approving an MCP deployment or during periodic shadow-server audits. Control identifiers match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Register every MCP server in API Center with an owner, risk classification, and security review date (`MCP09:2025`).
- [ ] Confirm that internal network and external discovery scans find no undocumented MCP endpoints or exposed non-standard ports (`MCP09:2025`).
- [ ] Isolate development, demo, and staging MCP servers from production virtual networks with separate credentials (`MCP09:2025`).
- [ ] Authenticate every remote MCP server request with Entra ID, enforce server-side authorization, and block anonymous production endpoints (`MCP-01`).
- [ ] Build remote MCP servers from approved templates using an official MCP SDK (`MCP-05`).
- [ ] On MCP specification 2026-07-28 servers, verify that `MCP-Protocol-Version` and `Mcp-Method` on every request, and `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, match the JSON-RPC body (`MCP-06`).
- [ ] Assign Azure Policy deny rules for approval tags, private networking, and approved Foundry MCP endpoints (`MCP09:2025`).
- [ ] Schedule weekly Resource Graph queries and Azure Resource Manager inventory checks across Container Apps, App Service, session pools, API Management, and Functions (`MCP09:2025`).
- [ ] Enforce client-side allowlists, such as GitHub Copilot `managed-settings.json` and Visual Studio Code `chat.mcp.access`, to restrict developers to approved MCP servers (`MCP09:2025`).
- [ ] Bind OAuth client credentials to the `issuer` of the authorization server that issued them, and never reuse them with another authorization server (`MCP-08`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
