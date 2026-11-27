---
summary: "Align OWASP MCP Top 10, 2025 edition with OWASP LLM Top 10 2025 and 2026 and OWASP Agentic Top 10 2026."
eyebrow: "OWASP MCP Top 10"
icon: swap-horizontal
---

# OWASP framework crosswalk

Use this crosswalk to align controls across 4 OWASP lists:

- [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10)
- [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/)
- [OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/top-10-for-llm-applications-2026/)
- [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/), by the Agentic Security Initiative (ASI), with Agentic Security Item IDs `ASI01` through `ASI10`

!!! note "Maintainer crosswalk"

    This crosswalk is a maintainer mapping by this guide's authors, not an official OWASP publication. OWASP publishes official LLM and Agentic mappings in Appendix A of those lists, but no MCP Top 10 crosswalk as of 2026-11-26.

## Why both LLM 2025 and LLM 2026 appear

OWASP published the OWASP LLM Top 10 2025 on 2024-11-17 and the 2026 edition in August 2026. Eight of 10 IDs, `LLM03` through `LLM10`, changed meaning. Excessive Agency moved from `LLM06:2025` to `LLM03:2026`, and Supply Chain moved from `LLM03:2025` to `LLM04:2026`.

The OWASP Agentic Top 10 2026, published 2025-12-09, still cites `:2025` LLM IDs on item pages. This table lists both editions and year-qualifies every ID to prevent mismatches.

## Crosswalk table

Primary entries mark direct overlap. Secondary entries apply only in the narrow cases in Rationale.

<!-- guide:crosswalk -->

## Upstream recommended controls

The [OWASP MCP Top 10 repository](https://github.com/OWASP/www-project-mcp-top-10) publishes 2 controls under `2025/recommended-controls/`.

### Client-side tool risk gating

OWASP merged [Client-side tool risk gating](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/Client-Side-Tool-Risk-Gating.md) on 2026-07-29. It runs on the MCP host with no server cooperation, new protocol fields, or signing infrastructure:

- Scores tools from L0 to L5 before model exposure and withholds tools above an exposure ceiling.
- Pins a SHA-256 fingerprint of tool name, description, and input schema on first use so later changes require human re-approval.
- Tracks per-call approval, but does not inspect tool results.

Upstream defines this risk scope:

- Maps to [[risk:MCP02]] and [[risk:MCP03]].
- Maps to [[risk:MCP06]] for blast radius reduction only.
- Maps to [[risk:MCP08]], [[risk:MCP09]], and [[risk:MCP10]].
- Excludes [[risk:MCP01]] and [[risk:MCP04]].
- Excludes [[risk:MCP05]] and [[risk:MCP07]].

Separately, the [Model Context Protocol (MCP) specification 2026-07-28 tools page](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) requires MCP clients to consider tool annotations untrusted unless they come from trusted servers.

### MCPS (MCP Secure)

OWASP merged [MCPS, or MCP Secure](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/MCPS-Cryptographic-Security-Layer.md) on 2026-04-14. One vendor, CyberSecAI Ltd, contributed this open-source cryptographic envelope around JSON-RPC. It defines ECDSA P-256 agent passports, signed messages, signed tool definitions with pinned schema hashes, trust levels L0 to L4, and a self-hostable trust authority.

Its Specification Enhancement Proposal (SEP), [SEP-2395](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2395), closed unmerged on 2026-03-15, so MCPS is not part of the MCP specification. Upstream defines this risk scope:

- Maps to [[risk:MCP01]] through [[risk:MCP04]].
- Maps to [[risk:MCP06]] through [[risk:MCP09]].
- Does not address [[risk:MCP05]] or [[risk:MCP10]].

