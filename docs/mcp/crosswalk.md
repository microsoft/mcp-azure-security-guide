---
summary: "This maintainer mapping aligns the OWASP MCP Top 10, 2025 edition with the OWASP LLM Top 10 2025 and 2026 and the OWASP Agentic Top 10 2026."
eyebrow: "OWASP MCP Top 10"
icon: swap-horizontal
---

# OWASP framework crosswalk

Use this crosswalk to align controls across the [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10), the [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/), the [OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/top-10-for-llm-applications-2026/), and the [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/). The Agentic Security Initiative (ASI) produced the OWASP Agentic Top 10 2026. Its IDs, `ASI01` through `ASI10`, stand for Agentic Security Items.

!!! note "Maintainer mapping"

    The authors of this guide maintain this crosswalk. It is not an official OWASP publication. OWASP publishes official mappings between the OWASP LLM Top 10 and the OWASP Agentic Top 10 in Appendix A of those documents. As of 2026-11-26, OWASP publishes no official crosswalk for the OWASP MCP Top 10.

## Why both LLM 2025 and LLM 2026 appear

OWASP published the OWASP LLM Top 10 2025 on 2024-11-17 and the OWASP LLM Top 10 2026 in August 2026. Between those editions, 8 of the 10 IDs, `LLM03` through `LLM10`, changed meaning. For example, Excessive Agency moved from `LLM06:2025` to `LLM03:2026`, and Supply Chain moved from `LLM03:2025` to `LLM04:2026`.

The OWASP Agentic Top 10 2026, published on 2025-12-09, still cites `:2025` LLM IDs on its item pages. To prevent mismatches across those 8 renumbered IDs, the table lists both editions and qualifies every ID with its publication year.

## Crosswalk table

Primary entries mark direct risk overlap. Secondary entries apply only in the narrow scenarios listed in the Rationale column.

<!-- guide:crosswalk -->

## Upstream recommended controls

The [OWASP MCP Top 10 repository](https://github.com/OWASP/www-project-mcp-top-10) publishes 2 recommended controls under `2025/recommended-controls/`:

- **[Client-side tool risk gating](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/Client-Side-Tool-Risk-Gating.md).** OWASP merged this control on 2026-07-29. It runs on the MCP host without server cooperation, new protocol fields, or signing infrastructure. The host scores each tool from L0 to L5 before exposing it to the model and withholds tools above an exposure ceiling. On first use, the host pins a SHA-256 fingerprint of the tool name, description, and input schema so later changes require human re-approval. The host also tracks per-call approval, but it does not inspect tool results. The upstream document maps this control to [[risk:MCP02]], [[risk:MCP03]], [[risk:MCP06]] for blast radius reduction only, [[risk:MCP08]], [[risk:MCP09]], and [[risk:MCP10]]. It excludes [[risk:MCP01]], [[risk:MCP04]], [[risk:MCP05]], and [[risk:MCP07]]. Separately, the [Model Context Protocol (MCP) specification 2026-07-28 tools page](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) requires MCP clients to consider tool annotations untrusted unless they come from trusted servers.
- **[MCPS, or MCP Secure](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/MCPS-Cryptographic-Security-Layer.md).** OWASP merged this control on 2026-04-14. A single vendor, CyberSecAI Ltd, contributed MCPS as an open-source cryptographic envelope around JSON-RPC. It defines ECDSA P-256 agent passports, signed messages, signed tool definitions with schema-hash pinning, trust levels L0 to L4, and a self-hostable trust authority. Its Specification Enhancement Proposal (SEP), [SEP-2395](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2395), closed unmerged on 2026-03-15, so MCPS is not part of the MCP specification. The upstream document maps MCPS to [[risk:MCP01]] through [[risk:MCP04]] and [[risk:MCP06]] through [[risk:MCP09]]. It states that MCPS does not address [[risk:MCP05]] or [[risk:MCP10]].

