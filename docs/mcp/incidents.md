---
summary: "Disclosed MCP incidents and research mapped to OWASP MCP Top 10 risks, advisories, and vendor responses."
eyebrow: "OWASP MCP Top 10"
icon: alert-circle
---

# MCP security incidents

The Model Context Protocol (MCP) incidents below stem from implementation bugs, malicious packages, or misconfiguration, not specification bugs. Open each card's primary source, then read the linked OWASP MCP Top 10, 2025 edition risk pages.

## Entry selection criteria

Every card meets 2 criteria:

- **Primary source.** Each cites at least 1 CVE, GitHub Security Advisory (GHSA), OSV malware record, vendor bulletin, or researcher demonstration, plus any vendor response.
- **Cause and evidence.** Each names 1 cause: client bug, server bug, supply chain attack, or misconfiguration. Each adds an evidence label: exploited in the wild, disclosed vulnerability, researcher demonstration against a real product, or research proof of concept. Research cards show only the research proof of concept label.

Every incident traces to a client, server, or SDK bug, a malicious third-party package, or untrusted input with broad permissions. Invariant Labs framed tool poisoning as a weakness in MCP mechanics, but no specification advisory or CVE classifies it as a protocol bug.

This guide's maintainers assign all OWASP MCP Top 10 mappings on this page because advisories omit OWASP IDs. No entry maps primarily to [[risk:MCP08]], [[risk:MCP09]], or [[risk:MCP10]]. Those appear only as secondary mappings for related control gaps.

Azure mitigations are maintainer suggestions that limit exposure or damage. They never replace the source remedy: a fixed version, package removal, or configuration change. Cards without an Azure mitigations line have no Azure mitigation.

## Disclosed incidents and research

Dates mark the first public advisory or researcher post, oldest first.

<!-- guide:incidents -->

