---
summary: "Practice OWASP MCP Top 10 controls in hands-on Azure labs with the open-source MCP Security Summit Workshop."
eyebrow: "Workshop"
icon: "school-outline"
---

# MCP Security Summit Workshop {#mcp-security-summit-workshop}

[Launch the Sherpa workshop](https://azure-samples.github.io/sherpa/) to practice securing Model Context Protocol (MCP) servers on Microsoft Azure through guided labs. The open-source [Azure-Samples/sherpa GitHub repository](https://github.com/Azure-Samples/sherpa) hosts the workshop for individual study and team training.

!!! spec "Changed in 2026-07-28"
    The Camp 2 Azure API Management policy rate-limits by `Mcp-Session-Id`. MCP specification 2026-07-28 removed that header along with `initialize` and protocol-level sessions. Read [What's new](../whats-new.md) before you adapt lab patterns to MCP specification 2026-07-28 deployments.

## Workshop overview

The Sherpa workshop covers six stages, starting with a local exploit and ending with a hardened Azure deployment:

- Base Camp builds a local MCP server with Python and FastMCP in Visual Studio Code, then runs credential and authorization exploits.
- Camp 1 configures managed identities for Azure resources, Azure Key Vault, and Microsoft Entra ID OAuth validation.
- Camp 2 deploys an API Management gateway with rate limiting, content safety, and network isolation.
- Camp 3 hardens tool inputs and outputs against injection and oversharing attacks.
- Camp 4 adds logging, dashboards, alerts, and incident response in Azure Monitor Application Insights.
- The Summit summarizes production deployment readiness across all camps.

This table maps each camp to the OWASP MCP Top 10 risks that it covers in hands-on labs or mentions without a lab step:

<!-- guide:camp-map -->

## What you learn {#what-youll-learn}

In the labs, you practice the security controls described in this guide:

- Configure authentication with managed identities and Entra ID.
- Store and retrieve secrets in Key Vault instead of source code or local files.
- Isolate MCP traffic with an Azure Virtual Network and Azure Private Link private endpoints.
- Capture tool telemetry and security alerts with Application Insights.
- Enforce authorization checks at both the gateway and the MCP server.
- Test MCP servers for command injection, prompt injection, and context oversharing.

## Prerequisites

You need these prerequisites to complete the workshop exercises:

- An Azure subscription.
- Basic familiarity with Azure services and command-line tools.
- Understanding of the OWASP MCP Top 10 risks covered in this guide.

Check the [Sherpa prerequisites page](https://azure-samples.github.io/sherpa/prerequisites/) for required local tools and versions.

## Getting started

Read the matching risk page before you run each lab so you see the attack mechanism and MCP specification 2026-07-28 controls ahead of the 2025-era lab scripts:

1. Read the [OWASP MCP Top 10](../mcp/index.md) pages that match the camp you plan to complete.
2. Check [What's new](../whats-new.md) to see where MCP specification 2026-07-28 differs from the workshop scripts.
3. Open the [Sherpa workshop](https://azure-samples.github.io/sherpa/) and follow the labs at your own pace.
4. Audit your own MCP server code with the [MCP implementation security review skill](../tools/security-review-skill.md) before you deploy to production.

## Feedback and contributions

The workshop is open source under the MIT license and accepts community contributions:

- Browse the lab source code, report issues, or open pull requests in the [Azure-Samples/sherpa GitHub repository](https://github.com/Azure-Samples/sherpa).
- Review the [Sherpa contributing guide](https://azure-samples.github.io/sherpa/resources/contributing/) before you submit new labs or fixes.
- Return to the [OWASP MCP Top 10 hub](../mcp/index.md) or [Enterprise patterns](../adoption/enterprise-patterns.md) when you adapt lab patterns for production.

