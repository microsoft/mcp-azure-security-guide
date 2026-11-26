---
risk: MCP02
---

# MCP02: Privilege Escalation via Scope Creep

## Key takeaways

- Define explicit [[svc:entra-id]] App Roles for each MCP tool capability and avoid broad admin roles.
- Assign each autonomous agent a dedicated identity with [[svc:entra-agent-id]] and govern groups of agents through blueprints.
- Enforce per-server tool allowlists and blocklists with [[svc:ai-gateway]] instead of relying on server-wide [[svc:apim]] policies.
- Restrict [[svc:azure-mcp-server]] to the minimum namespaces or tools and enable read-only mode whenever write access is unnecessary.
- Reject mismatches between `Mcp-Method` or `Mcp-Name` headers and the JSON-RPC request body with HTTP 400 and error `-32020` at the MCP server.
- Set maximum expiration periods on elevated role assignments with Privileged Identity Management and run recurring [Entra ID access reviews](https://learn.microsoft.com/en-us/entra/id-governance/access-reviews-overview).

## Real-world scenario

![Illustration of a code quality MCP server keeping deprecated README write permissions until a phished developer account inherits them](../images/mcp02-scenario.webp)

!!! attack "Scenario: The feature that never left"

    Madeline's team builds an MCP server to help developers check code quality. Initially, it only needs read-only access to GitHub repositories. Six months later, a new feature requires write access to update README files. A developer grants write permissions, the feature launches, and the team moves on.

    A year later, the README feature is deprecated but the write permissions remain. When a developer's credentials are later compromised through a phishing attack, the attacker inherits the MCP server's accumulated permissions. What began as a read-only tool can now read and modify production repositories, inject malicious code, and alter build pipelines.

    The permissions didn't change suddenly. They quietly grew and were never reduced.

    <!-- guide:seen-in-production -->

## Understanding the risk

Permissions tend to expand over time but rarely contract. As MCP servers evolve, new features often require additional scopes, roles, or privileges. When features are removed or changed, those permissions are rarely revisited.

This creates scope creep, where an MCP server accumulates more authority than it actively uses. Because MCP servers often operate as shared services on behalf of many users, excess permissions widen the blast radius. A single compromised token, identity, or service account can unlock capabilities that were never intended to be exposed.

The Model Context Protocol (MCP) specification 2026-07-28 defines explicit request metadata headers under Specification Enhancement Proposal (SEP) `SEP-2243` for [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). Clients send `MCP-Protocol-Version` and `Mcp-Method` on every request, and send `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get` requests (plus `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is enabled). Any MCP server that processes the request body must reject a mismatch between these headers and the JSON-RPC body with HTTP 400 and JSON-RPC error `-32020` (`HeaderMismatchError`). Relying on gateway header checks without server-side body verification lets a caller bypass per-tool rules by spoofing headers.

Default-open tool configurations compound scope creep on the host side. For example, in Microsoft Foundry's MCP tool, passing an empty `allowed_tools` list (`[]`) permits every tool exposed by the MCP server rather than zero tools.

<!-- guide:diagram mcp02-attack -->

## The Azure solution

Reducing privilege creep requires intentional permission design, automatic expiration, per-tool enforcement, and continuous review.

| Control | Service | Status | Layer |
|---|---|---|---|
| Per-agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-agent-id-platform]] | Identity |
| Conditional Access for agent identities | [[svc:entra-agent-id]] | [[status:entra-ca-agent-identities]] | Identity |
| Recurring entitlement reviews | [[svc:entra-id]] | [[status:entra-access-reviews]] | Governance |
| Per-server tool allowlists and blocklists | [[svc:ai-gateway]] | [[status:ai-gateway-tool-controls]] | Gateway |
| Server-wide token and scope validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Per-tool header routing in API Management | [[svc:apim]] | [[status:apim-mcp-header-routing]] | Gateway |
| Namespace, tool, and read-only scoping | [[svc:azure-mcp-server]] | [[status:azure-mcp-server-3]] | Server |
| Host-side `allowed_tools` and approval gates | [[svc:foundry]] | [[status:foundry-mcp-tool]] | Host |
| Allowed-tools posture recommendation | [[svc:defender-for-cloud]] | [[status:defender-mcp-allowed-tools]] | Monitoring |

<!-- guide:diagram mcp02-solution -->

### Identity and least-privilege roles

Define explicit, capability-based Microsoft Entra ID App Roles aligned to specific MCP tools, such as `mcp.repos.read` or `mcp.docs.update`. Avoid broad or catch-all roles that grant more access than required.

Assign each autonomous agent its own identity with [[svc:entra-agent-id]] instead of sharing a traditional service principal across agents. Agent identities are single-tenant service principals with an `agent` subtype. Group related agents under an agent identity blueprint so a single Conditional Access policy covers every identity created from that blueprint. Extended agent security features and Conditional Access for agents require Microsoft Agent 365 (included in Microsoft 365 E7 or available as an add-on) plus Entra ID P1 or E3. Agent-identity Conditional Access policies do not cover delegated on-behalf-of user requests, which follow the signed-in user's policies.

Enforce time-bound role assignments so elevated permissions expire automatically. Use Privileged Identity Management (PIM) for administrative operations so operators must activate elevated roles for a limited window with an approval gate and an audit trail.

### Gateway tool controls and API Management limits

Use [[svc:ai-gateway]] as the documented gateway control for restricting individual tools. Azure AI Gateway enforces per-server `allowList`, `blockList` (where block wins), `accessState`, and request rate limits before forwarding calls to backends. It also supports stateless MCP specification 2026-07-28 requests ([[status:ai-gateway-mcp-2026-07-28]]).

!!! warning "API Management policies apply to all tools on a server"

    In [[svc:apim]], policies apply to every API operation exposed as a tool on an MCP server, not to individual tools. Forwarding and policy branching on `Mcp-Method` and `Mcp-Name` headers in API Management is not yet verified ([[status:apim-mcp-header-routing]]). Do not publish or rely on an API Management policy that branches on `Mcp-Method` or `Mcp-Name` as a working per-tool control. Split high-privilege write tools onto a separate MCP server with its own audience and scope requirements, or enforce per-tool allowlists in [[svc:ai-gateway]] and in your MCP server code.

An intermediary that enforces policy on mirrored MCP headers should also verify that `MCP-Protocol-Version` names a revision requiring header-body validation and reject requests that do not meet that requirement.

### Server and host tool scoping

Pin [[svc:azure-mcp-server]] to stable version 3.0 or later because the npm `latest` tag points to a 4.0 beta. Restrict the exposed tools with `--namespace`, `--tool`, and `--read-only`, and pair those flags with Azure RBAC so callers can reach only authorized Azure resources.

When connecting an MCP server to the [[svc:foundry]] MCP tool, list approved tool names in `allowed_tools` and enable `require_approval` for state-changing operations. Track missing allowlists with the [[svc:defender-for-cloud]] recommendation for Foundry MCP allowed tools ([[status:defender-mcp-allowed-tools]]).

### Policy-as-code, change management, and access reviews

Encode MCP role assignments, scope mappings, and tool allowlists as policy-as-code in Bicep, Terraform, or Open Policy Agent Rego rules. Enforce those definitions in CI/CD pull request checks with separation of duties and human approval for non-routine permission grants. Record every permission change in immutable, tamper-evident audit logs.

!!! warning "Azure does not reduce permissions automatically"

    Azure doesn't automatically reduce permissions based on actual usage. You'll need to implement recurring access reviews with [[svc:entra-id]] ([[status:entra-access-reviews]]) and manually audit which permissions are being used versus which are just sitting unused.

### Network security

Place MCP servers and downstream data stores inside an [[svc:virtual-network]] and expose backends through [[svc:private-link]] so callers cannot bypass gateway token checks or tool allowlists. Attach a network security group to the MCP server subnet that permits inbound traffic only from your [[svc:ai-gateway]] or [[svc:apim]] instance. Separate read-only MCP servers from write-capable MCP servers across distinct endpoints or subnets so network rules reinforce your scope boundaries.

## Implement

Apply these controls together. Enforce server-wide token and scope checks at the gateway, restrict exposed tools on the server, and verify header-body consistency and per-tool scopes inside your MCP server code.

=== "API Management policy"

    Attach this policy in the `<inbound>` section of your MCP server API in Azure API Management to validate the token audience, client application, and required `scp` claim for the server. Replace the placeholders with your tenant, client, and audience values, and test the `scp` claim check against a real token from your tenant.

    ```xml
    <inbound>
        <base />
        <validate-azure-ad-token tenant-id="{{tenant-id}}" header-name="Authorization"
            failed-validation-httpcode="401"
            failed-validation-error-message="Unauthorized. Access token is missing or invalid."
            output-token-variable-name="jwt">
            <client-application-ids>
                <application-id>{{client-app-id}}</application-id>
            </client-application-ids>
            <audiences>
                <audience>{{mcp-audience}}</audience>
            </audiences>
            <required-claims>
                <claim name="scp" match="any" separator=" ">
                    <value>mcp.repos.read</value>
                </claim>
            </required-claims>
        </validate-azure-ad-token>
    </inbound>
    ```

=== "Bash"

    Pin Azure MCP Server to the stable 3.0.0 release and restrict exposed tools to the minimum namespaces or tool names needed. Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

    ```bash
    # Run only read-only storage tools (7 tools in Azure MCP Server 3.0.0)
    npx -y @azure/mcp@3.0.0 server start \
        --namespace storage \
        --read-only

    # Expose a single explicitly approved tool (--tool cannot be combined with --namespace)
    npx -y @azure/mcp@3.0.0 server start \
        --tool storage_account_list \
        --read-only
    ```

=== "Python"

    Validate `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` against the parsed JSON-RPC body before checking per-tool scopes. Reject any header-body mismatch with HTTP 400 and JSON-RPC error `-32020`.

    ```python
    from collections.abc import Mapping
    from typing import Any

    HEADER_MISMATCH_CODE = -32020
    NAMED_METHODS = {
        "tools/call": "name",
        "resources/read": "uri",
        "prompts/get": "name",
        "tasks/get": "taskId",
        "tasks/update": "taskId",
        "tasks/cancel": "taskId",
    }
    TOOL_REQUIRED_SCOPES = {
        "check_code_quality": "mcp.repos.read",
        "update_readme": "mcp.docs.update",
    }


    def authorize_mcp_request(
        headers: Mapping[str, str],
        body: Mapping[str, Any],
        token_scopes: set[str],
    ) -> tuple[int, dict[str, Any] | None]:
        """Verify 2026-07-28 header-body consistency and per-tool scopes."""
        method = body.get("method")
        params = body.get("params") or {}
        meta = params.get("_meta") or {}

        header_version = headers.get("MCP-Protocol-Version")
        body_version = meta.get("io.modelcontextprotocol/protocolVersion")
        header_method = headers.get("Mcp-Method")

        if header_method != method or (body_version and header_version != body_version):
            return 400, {
                "code": HEADER_MISMATCH_CODE,
                "message": "HeaderMismatch: MCP headers do not match request body.",
            }

        name_field = NAMED_METHODS.get(str(method))
        if name_field:
            expected_name = params.get(name_field)
            if headers.get("Mcp-Name") != expected_name:
                return 400, {
                    "code": HEADER_MISMATCH_CODE,
                    "message": "HeaderMismatch: Mcp-Name does not match request body.",
                }

        if method == "tools/call":
            tool_name = params.get("name")
            required_scope = TOOL_REQUIRED_SCOPES.get(str(tool_name))
            if required_scope is None or required_scope not in token_scopes:
                return 403, {
                    "code": -32603,
                    "message": "Forbidden: caller lacks the required scope for this tool.",
                }

        return 200, None
    ```

## Detect and respond

Monitor both permission grants in Microsoft Entra ID and authorization rejections at your gateway so you spot scope creep and abuse early.

Run this Kusto query in Azure Monitor Log Analytics to find new App Role assignments, delegated permission grants, and privileged role activations over the last 24 hours:

```kusto
// Requires Microsoft Entra ID AuditLogs forwarded to Log Analytics
AuditLogs
| where TimeGenerated > ago(24h)
| where OperationName in (
    "Add app role assignment to service principal",
    "Add delegated permission grant",
    "Add member to role",
    "Update application"
)
| extend InitiatedByUser = tostring(InitiatedBy.user.userPrincipalName)
| extend TargetResource = tostring(TargetResources[0].displayName)
| project TimeGenerated, OperationName, InitiatedByUser, TargetResource, Result
| order by TimeGenerated desc
```

Run this Kusto query to find repeated authorization failures or `-32020` header-mismatch rejections on your MCP gateway endpoint:

```kusto
// Requires Azure API Management diagnostic logs forwarded to Log Analytics
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| where ResponseCode in (400, 401, 403)
| where Url has "/mcp"
| summarize RejectionCount = count() by CallerIpAddress, ApiId, ResponseCode, bin(TimeGenerated, 15m)
| where RejectionCount >= 5
| order by TimeGenerated desc, RejectionCount desc
```

When an alert indicates unexpected scope expansion or unauthorized tool calls, take these steps:

1. Revoke refresh tokens or disable the affected user account or Entra Agent ID identity in Microsoft Entra ID.
2. Add the abused tool to the server's `blockList` in Azure AI Gateway (block overrides allow) or remove the elevated App Role assignment.
3. Review downstream repositories, build pipelines, and Azure resources accessed during the exposure window using the audit signals in [[risk:MCP08]].
4. Rotate any downstream credentials reachable from the MCP server and complete an Entra ID access review before restoring access.

## Review checklist

Use these checks alongside the `mcp-implementation-security-review` skill before releasing an MCP server or approving a permission change:

- [ ] Every inbound request is authenticated and authorized on every call at the server boundary, with unique server `aud` validation and no token passthrough (`MCP-01`).
- [ ] App Roles and OAuth scopes follow least privilege, with no wildcard or broad admin scopes unless documented and approved (`MCP02:2025`).
- [ ] Tools cannot expand their own permissions or register new privileged capabilities at runtime (`MCP02:2025`).
- [ ] Autonomous agents use dedicated Entra Agent ID identities governed by blueprints and Conditional Access instead of shared service principals (`MCP-01`, `MCP02:2025`).
- [ ] Per-tool allowlists are enforced in Azure AI Gateway or server code rather than relying on server-wide API Management policies or an empty Foundry `allowed_tools` list (`MCP02:2025`).
- [ ] Streamable HTTP servers targeting MCP specification 2026-07-28 verify `MCP-Protocol-Version`, `Mcp-Method`, and applicable `Mcp-Name` headers against the JSON-RPC body and reject mismatches with HTTP 400 and `-32020` (`MCP-06`).
- [ ] Azure MCP Server deployments pin stable 3.0 or later, restrict exposed tools with `--namespace`, `--tool`, or `--read-only`, and omit all `--dangerously-disable-*` flags (`MCP02:2025`).
- [ ] Permission definitions live in policy-as-code with pull request review, time-bound PIM elevation for admin roles, and scheduled Entra ID access reviews (`MCP02:2025`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
