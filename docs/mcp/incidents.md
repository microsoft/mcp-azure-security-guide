---
summary: "Review disclosed MCP security incidents and research demonstrations mapped to OWASP MCP Top 10 risks, with primary advisories and vendor responses."
eyebrow: "OWASP MCP Top 10"
icon: alert-circle
---

# MCP security incidents

Each card records a disclosed security incident or research demonstration in Model Context Protocol (MCP) clients, servers, SDKs, or packages. Every card links to its primary advisory or vendor notice and to the related OWASP MCP Top 10, 2025 edition risk pages.

## Entry selection criteria

Every entry meets 2 criteria:

- **Primary source verification.** Each entry cites at least 1 primary record: a CVE, a GitHub Security Advisory (GHSA), an OSV malware record, a vendor security bulletin, or a published researcher demonstration. When a vendor responded, the card links to that response.
- **Concrete classification.** Each card labels the root cause as a client bug, server bug, supply chain attack, or misconfiguration. Each card also adds an evidence label: exploited in the wild, disclosed vulnerability, researcher demonstration against a real product, or research proof of concept. Research entries show only the research proof of concept label.

None of these entries is a flaw in the MCP specification. Every incident traces to a client, server, or SDK bug, to a malicious third-party package, or to untrusted input paired with broad permissions. Invariant Labs framed its tool poisoning proof of concept as a weakness in MCP mechanics. No specification advisory or CVE classifies it as a protocol bug.

All OWASP MCP Top 10 mappings on this page are maintainer mappings because the primary advisories do not assign OWASP MCP IDs. No primary-sourced incident has [[risk:MCP08]], [[risk:MCP09]], or [[risk:MCP10]] as its primary risk. Those IDs appear only as secondary mappings where an incident illustrates a related control gap.

The Azure mitigations on each card are maintainer suggestions that reduce exposure or limit damage. They do not replace the remedy in the card's sources: installing a fixed version, removing a malicious package, or applying a configuration change. A card with no Azure mitigations line has no Azure mitigation that applies.

## Disclosed incidents and research

Each date is the first public advisory or researcher post. Cards run from oldest to newest.

<!-- guide:incidents -->

