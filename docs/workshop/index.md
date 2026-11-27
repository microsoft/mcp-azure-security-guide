---
summary: "Practice OWASP MCP Top 10 controls on Microsoft Azure in the Sherpa workshop."
eyebrow: "Workshop"
icon: "school-outline"
---

# MCP Security Summit Workshop {#mcp-security-summit-workshop}

[Launch the Sherpa workshop](https://azure-samples.github.io/sherpa/) for guided Model Context Protocol (MCP) labs. The open-source [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa) repository supports individual study and team training.

!!! spec "Changed in 2026-07-28"
    Camp 2's Azure API Management policy rate-limits by `Mcp-Session-Id`. MCP specification 2026-07-28 removed `Mcp-Session-Id`, `initialize`, and protocol-level sessions. Read [What's new](../whats-new.md) before you adapt labs.

## Workshop overview

Six stages run from a local exploit to a hardened Azure deployment:

- Base Camp builds a local MCP server with Python and FastMCP in Visual Studio Code, then runs credential and authorization exploits.
- Camp 1 configures managed identities for Azure resources, Azure Key Vault, and Microsoft Entra ID OAuth validation.
- Camp 2 deploys an API Management gateway with rate limits, content safety, and network isolation.
- Camp 3 hardens tool inputs and outputs against injection and context over-exposure.
- Camp 4 adds logging, dashboards, alerts, and incident response in Azure Monitor Application Insights.
- The Summit checks production readiness across all camps.

Each camp covers OWASP MCP Top 10 risks by hands-on lab or mention:

<!-- guide:camp-map -->

## What you learn {#what-youll-learn}

The labs teach six controls:

- Configure authentication with managed identities and Entra ID.
- Store and read secrets in Key Vault, not code or local files.
- Isolate traffic with an Azure Virtual Network and Azure Private Link private endpoints.
- Capture tool telemetry and security alerts in Application Insights.
- Enforce authorization at the gateway and the MCP server.
- Test MCP servers for command injection, prompt injection, and context over-exposure.

## Prerequisites

You need these prerequisites to complete the workshop exercises:

- An Azure subscription.
- Basic familiarity with Azure services and command-line tools.
- Familiarity with the OWASP MCP Top 10 risks in this guide.

Check [Sherpa prerequisites](https://azure-samples.github.io/sherpa/prerequisites/) for required local tools and versions.

## Getting started

Review attacks and specification 2026-07-28 controls before you run the 2025-era lab scripts:

1. Read the [OWASP MCP Top 10](../mcp/index.md) pages for your camp.
2. Check [What's new](../whats-new.md) where specification 2026-07-28 differs from workshop scripts.
3. Open the [Sherpa workshop](https://azure-samples.github.io/sherpa/) and run labs at your own pace.
4. Audit your MCP server code with the [MCP implementation security review skill](../tools/security-review-skill.md) before production.

## Feedback and contributions

The workshop uses the MIT license and accepts contributions:

- Browse code, report issues, or open pull requests in [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa).
- Read the [Sherpa contribution guide](https://azure-samples.github.io/sherpa/resources/contributing/) before you submit labs or fixes.
- Return to [OWASP MCP Top 10](../mcp/index.md) or [Enterprise patterns](../adoption/enterprise-patterns.md) to adapt lab patterns for production.

