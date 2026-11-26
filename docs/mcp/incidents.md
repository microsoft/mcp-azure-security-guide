---
summary: "Disclosed MCP security incidents and research demonstrations, mapped to OWASP MCP Top 10 risks with primary advisories and vendor responses."
eyebrow: "OWASP MCP Top 10"
icon: alert-circle
---

# MCP security incidents

This catalog tracks disclosed security incidents and research demonstrations involving Model Context Protocol (MCP) clients, servers, SDKs, and packages. Each entry links to its primary advisory or vendor notice and to the related OWASP MCP Top 10, 2025 edition risk pages.

## Entry selection criteria

Every entry meets two criteria:

- **Primary source verification.** Each entry cites at least one primary record, such as a CVE, a GitHub Security Advisory (GHSA), an OSV malware record, a vendor security bulletin, or a published researcher demonstration. Where a vendor responded, the entry links that response.
- **Concrete classification.** Each card labels the root cause as a client bug, server bug, supply chain attack, or misconfiguration, and adds an evidence label: exploited in the wild, disclosed vulnerability, researcher demonstration against a real product, or research proof of concept. Research entries show only the research proof of concept label.

None of the entries below is a flaw in the MCP specification. Every incident traces to an implementation bug in a client, server, or SDK, a malicious third-party package, or a deployment that paired untrusted input with broad permissions. Invariant Labs framed its tool poisoning proof of concept as a weakness in MCP mechanics, but no specification advisory or CVE classifies it as a protocol bug.

All OWASP MCP Top 10 mappings on this page are maintainer mappings, because the primary advisories do not assign OWASP MCP IDs. No primary-sourced incident maps primarily to [[risk:MCP08]], [[risk:MCP09]], or [[risk:MCP10]], so those IDs appear only as secondary mappings where an incident illustrates a related control gap.

The Azure controls on each card are maintainer suggestions that reduce exposure or limit damage. None of them fixes the underlying bug, so install the vendor's fixed version. A card with no Azure controls has no Azure control that applies.

## Disclosed incidents and research

Each date is the first public advisory or researcher post. Cards run from oldest to newest.

<!-- guide:incidents -->

