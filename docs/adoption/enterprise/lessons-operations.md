---
summary: "Production lessons on tool curation, phased rollouts, first-class audit trails, adversarial testing, versioning, and network egress boundaries."
eyebrow: "Adoption · Operate"
journey: operate
---

# Lessons on governance, telemetry, and testing

<!-- guide:journey -->

This page is for platform engineers, security reviewers, and operations teams who curate MCP tool catalogs, build audit pipelines, test for agent threats, and enforce egress boundaries.

## Curate tools intentionally

**Mistake:** Publishing every internal API endpoint as an MCP tool without reviewing sensitivity, tool descriptions, or composition risks.

**Why it matters:** Agents invoke tools that are not production-ready, misread vague descriptions, or chain low-risk tools (`list_all_users` plus `export_data`) into high-risk actions.

**Azure approach:** Register approved servers in [[cap:api-center-mcp-registry]] and run every proposed tool through a seven-step review before listing it:

1. Propose the tool with clear input and output schemas.
2. Threat-model trust boundaries and tool-chaining risks.
3. Review the tool description for clarity and ambiguity.
4. Classify the sensitivity of the underlying data.
5. Run adversarial prompt tests against the tool.
6. Approve and register the tool in [[svc:api-center]] with ownership metadata.
7. Monitor production invocations and prune unused tools quarterly.

```yaml
tool:
  name: get_customer_details
  version: 1.2.0
  sensitivity: Confidential
  requires_approval: false
  allowed_roles:
    - sales.read
    - support.read
  description: "Retrieves customer details by ID. Returns name, email, and account status."
  approved_by: "security-team@contoso.com"
  approved_date: "2026-11-26"
  review_frequency: "Quarterly"
```

Keep experimental or internal-only tools hidden from default discovery so agents see only tools they have permission to invoke.

## Start small and expand gradually

**Mistake:** Exposing 50 or more REST endpoints as MCP tools in week one before validating monitoring and governance.

**Why it matters:** Large tool sets expand the blast radius, degrade model tool selection, and leave no baseline for anomaly detection.

**Azure approach:** Roll out in stages across development, staging, and production. Start with 3 to 5 read-only tools, monitor telemetry in [[svc:app-insights]] for 2 to 4 weeks, expand read coverage once controls hold, and introduce write tools only behind human approval workflows. Enforce deployment gates with [[cap:azure-policy-deny]] and [[cap:azure-policy-foundry-mcp-tools]].

## Make audit trails first-class

**Mistake:** Deploying MCP servers without logging which agent and user invoked each tool, with what parameters, and with what outcome.

**Why it matters:** Without structured telemetry, you cannot detect abuse, troubleshoot failures, or produce compliance evidence for GDPR, HIPAA, SOC 2, or ISO 27001.

**Azure approach:** Emit structured custom events to [[svc:app-insights]], centralize them in [[svc:log-analytics]], build operational dashboards in [[svc:azure-monitor]], and create threat detection rules in [[svc:sentinel]].

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol sessions and `Mcp-Session-Id`. Log a correlation ID and any application-issued opaque state handle instead of a protocol session ID. See [What's new](../../whats-new.md).

```json
{
  "timestamp": "2026-11-26T10:30:00Z",
  "correlation_id": "abc-123-def-456",
  "agent_id": "sales-copilot-01",
  "user": {
    "oid": "00000000-0000-0000-0000-000000000001",
    "upn": "alice@contoso.com",
    "roles": ["sales.read"]
  },
  "tool": {
    "name": "get_customer_details",
    "version": "1.2.0",
    "result_status": "success",
    "response_size_bytes": 2048,
    "duration_ms": 145
  },
  "context": {
    "state_handle": "handle-789",
    "previous_tools": ["search_customers", "get_customer_details"],
    "prompt_hash": "sha256-placeholder"
  },
  "security": {
    "filtered": false,
    "approval_required": false
  }
}
```

Never log full prompt text, raw PII from tool responses, or credentials. Hash or redact sensitive inputs, and route high-sensitivity tool records to a restricted audit workspace.

Use separate Kusto queries in [[svc:log-analytics]] to monitor custom `ToolInvocations` events (replace table and column names with your workspace schema):

=== "Unusual export volume"

    ```kql
    ToolInvocations
    | where TimeGenerated > ago(1h)
    | where tool_name == "export_customer_data"
    | summarize Count = count() by user_upn
    | where Count > 10
    | project user_upn, Count, AlertMessage = "Unusual export activity"
    ```

=== "Authorization failures"

    ```kql
    ToolInvocations
    | where result_status == "unauthorized"
    | summarize FailedAttempts = count() by user_upn, tool_name
    | order by FailedAttempts desc
    ```

=== "Tool adoption"

    ```kql
    ToolInvocations
    | where TimeGenerated > ago(7d)
    | summarize Invocations = count() by tool_name
    | order by Invocations desc
    ```

Configure [[svc:sentinel]] alerts for high per-user invocation rates (more than 100 per hour), repeated authorization failures (more than 5 per hour), out-of-hours use of restricted tools, large data exports (more than 10 MB), and invocations of uncataloged tools.

## Test for MCP-specific threats

**Mistake:** Running only functional tests and skipping threat modeling, penetration testing, and adversarial prompt validation.

**Why it matters:** Functional tests do not expose indirect prompt injection, poisoned tool descriptions, parameter manipulation, or unauthorized tool chaining.

**Azure approach:** Fold MCP servers into your application security and red-team programs:

- **Threat modeling:** Map trust boundaries between agents, MCP servers, and backends with the Microsoft Threat Modeling Tool before deployment.
- **Adversarial testing:** Test hidden instruction overrides, unauthorized admin tool requests, secret exfiltration attempts, multi-tool chaining, and SQL or command injection payloads in tool arguments.
- **CI/CD scanning:** Run static code analysis, container image scanning with [[svc:defender-for-cloud]] (Defender for Containers), secret scanning, dependency scanning (Dependabot), and IaC scanning with Defender for DevOps.
- **Continuous red teaming:** Re-run adversarial suites on every new tool release and conduct quarterly MCP red-team exercises.

Verify eight threat classes before production launch: prompt injection, command injection, tool poisoning, privilege escalation, authorization bypass, token leakage in logs or errors, external data exfiltration, and rate-limit evasion.

## Version servers like APIs

**Mistake:** Deploying container images with floating `latest` tags or changing tool schemas without a deprecation path.

**Why it matters:** Unannounced schema changes break connected agents and remove any clean rollback path when a release introduces a security regression.

**Azure approach:** Tag images with semantic versions (`crm-mcp:1.2.0`) in Azure Container Registry with vulnerability scanning enabled, run parallel versions with traffic splitting in [[svc:container-apps]], and publish version histories and deprecation notices in [[svc:api-center]]. Increment major versions for breaking changes, minor versions for new tools or optional parameters, and patch versions for bug fixes.

## Enforce strict network boundaries

**Mistake:** Allowing MCP servers unrestricted outbound internet access.

**Why it matters:** A compromised server, poisoned tool, or prompt injection can exfiltrate data to attacker-controlled hosts or establish command-and-control channels.

**Azure approach:** Deploy MCP servers inside an [[svc:virtual-network]] with strict network security group rules, route Azure data access over [[svc:private-link]], and default-deny all other egress through [[cap:azure-firewall-fqdn]]. Allowlist only required endpoints (such as `*.database.windows.net`, `*.documents.azure.com`, and `login.microsoftonline.com`), log blocked attempts with network security group flow logs, and alert on unexpected outbound destinations.

## Operations checklist

- [ ] Review and register every production tool in [[svc:api-center]] with owner, sensitivity, and quarterly review metadata.
- [ ] Log structured tool invocations with correlation IDs and user claims to [[svc:log-analytics]], without logging secrets or raw PII.
- [ ] Run adversarial prompt, injection, and tool-chaining tests before releasing new or updated tools.
- [ ] Pin immutable semantic version tags on all MCP server container images.
- [ ] Enforce default-deny outbound traffic with [[svc:azure-firewall]] FQDN allowlists and [[svc:private-link]].

## Related risks and next steps

Related risks: [[risk:MCP02]] [[risk:MCP03]] [[risk:MCP04]] [[risk:MCP06]] [[risk:MCP08]] [[risk:MCP09]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Extensions governance](../extensions-governance.md).
