---
summary: "Pair the OWASP MCP Top 10 guidance with hands-on Azure labs in the open-source Sherpa MCP Security Workshop."
eyebrow: "Workshop"
icon: "school-outline"
---

# MCP Security Summit workshop {#mcp-security-summit-workshop}

[Launch the MCP Security Workshop](https://azure-samples.github.io/sherpa/) to practice securing MCP servers on Azure through guided labs. The workshop lives in the open-source [Azure-Samples/sherpa GitHub repository](https://github.com/Azure-Samples/sherpa) and supports both individual study and team training sessions.

!!! spec "Changed in 2026-07-28"
    Sherpa documentation states alignment with MCP specification 2025-11-25, while lab scripts send `protocolVersion` `2024-11-05` (`2025-03-26` in one Camp 2 sample) and rely on `initialize` and `Mcp-Session-Id`. The Camp 2 Azure API Management policy also rate-limits by `Mcp-Session-Id`. Model Context Protocol (MCP) specification 2026-07-28 removed `initialize` and protocol-level sessions. Read [What's new](../whats-new.md) before adapting lab patterns to new 2026-07-28 deployments.

## Workshop overview

The Sherpa workshop organizes hands-on exercises into six stages that move from a first local exploit to a hardened Azure deployment:

- Base Camp builds a local Python and FastMCP server in Visual Studio Code and runs your first credential and authorization exploits.
- Camp 1 configures managed identities for Azure resources, Azure Key Vault, and Microsoft Entra ID OAuth validation.
- Camp 2 deploys an API Management gateway with rate limiting, content safety, and network isolation.
- Camp 3 hardens tool inputs and outputs against injection and oversharing attacks.
- Camp 4 adds logging, dashboards, alerts, and incident response in Azure Monitor Application Insights.
- The Summit summarizes production deployment readiness across all camps.

The table below maps each camp to the OWASP MCP Top 10 risks covered in hands-on labs or mentioned without a lab step:

<!-- guide:camp-map -->

## What you learn {#what-youll-learn}

In the labs, you practice the security controls described in this guide:

- Configure authentication with managed identities and Entra ID.
- Store and retrieve secrets in Key Vault instead of source code or local files.
- Isolate MCP traffic with an Azure Virtual Network and Azure Private Link private endpoints.
- Capture tool telemetry and security alerts with Application Insights.
- Enforce gateway and server authorization checks.
- Test MCP servers for command injection, prompt injection, and context oversharing.

## Prerequisites

To complete the workshop exercises, you need:

- An Azure subscription.
- Basic familiarity with Azure services and command-line tools.
- Understanding of the OWASP MCP Top 10 risks covered in this guide.

Check the [Sherpa prerequisites page](https://azure-samples.github.io/sherpa/prerequisites/) for required local tools and versions.

## Getting started

Read the theory in this guide before running each lab. Reviewing the risk page first helps you understand the attack mechanism and the 2026-07-28 protocol controls before you run the 2025-era lab scripts:

1. Read the [OWASP MCP Top 10](../mcp/index.md) pages that match the camp you plan to complete.
2. Check [What's new](../whats-new.md) to see where MCP specification 2026-07-28 differs from the workshop scripts.
3. Open the [MCP Security Workshop](https://azure-samples.github.io/sherpa/) and follow the labs at your own pace.
4. Audit your own MCP server code with the [MCP implementation security review skill](../tools/security-review-skill.md) before deploying to production.

## Feedback and contributions

The workshop is open source under the MIT license and accepts community contributions:

- Browse the lab source code, report issues, or open pull requests in the [Azure-Samples/sherpa GitHub repository](https://github.com/Azure-Samples/sherpa).
- Review the [Sherpa contributing guide](https://azure-samples.github.io/sherpa/resources/contributing/) before submitting new labs or fixes.
- Return to the [OWASP MCP Top 10 hub](../mcp/index.md) or [Enterprise patterns](../adoption/enterprise-patterns.md) when translating lab patterns into production architecture.

