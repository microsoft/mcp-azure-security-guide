---
summary: "Maintainer mapping between the OWASP MCP Top 10, 2025 edition, the OWASP LLM Top 10 2025 and 2026 editions, and the OWASP Agentic Top 10 2026."
eyebrow: "OWASP MCP Top 10"
icon: swap-horizontal
---

# OWASP framework crosswalk

Use this crosswalk to align controls across the [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10), the [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/), the [OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/top-10-for-llm-applications-2026/), and the [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/). The Agentic Security Initiative (ASI) produced the OWASP Agentic Top 10 2026, whose IDs (`ASI01` through `ASI10`) stand for Agentic Security Items.

!!! note "Maintainer mapping"

    This crosswalk is maintained by the authors of this guide and is not an official OWASP publication. OWASP publishes official mappings between the LLM Top 10 and the Agentic Top 10 in Appendix A of those documents, and as of 2026-11-26, OWASP publishes no official crosswalk for the OWASP MCP Top 10.

## Why both LLM 2025 and LLM 2026 appear

OWASP published the OWASP LLM Top 10 2025 on 2024-11-17 and the OWASP LLM Top 10 2026 in August 2026. Eight of the ten IDs, `LLM03` through `LLM10`, changed meaning between those two editions. For example, Excessive Agency moved from `LLM06:2025` to `LLM03:2026`, and Supply Chain moved from `LLM03:2025` to `LLM04:2026`.

The OWASP Agentic Top 10 2026, published 2025-12-09, still cites `:2025` LLM IDs on its item pages. Because eight IDs changed meaning, the table lists both editions and qualifies every ID with its publication year.

## Crosswalk table

Primary entries reflect direct risk overlap. Secondary entries apply only in narrow scenarios described in the rationale column.

<!-- guide:crosswalk -->

## Upstream recommended controls

The [OWASP MCP Top 10 repository](https://github.com/OWASP/www-project-mcp-top-10) publishes two recommended controls under `2025/recommended-controls/`:

- **[Client-side tool risk gating](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/Client-Side-Tool-Risk-Gating.md)** was merged on 2026-07-29. This control runs on the MCP host and needs no server cooperation, no new protocol fields, and no signing infrastructure. The host scores each tool from L0 to L5 before exposing it to the model and withholds tools above an exposure ceiling. It also pins a SHA-256 fingerprint of the tool name, description, and input schema on first use so changes require human re-approval, and it tracks per-call approval. The upstream document maps it to [[risk:MCP02]], [[risk:MCP03]], [[risk:MCP06]] for blast radius reduction only, [[risk:MCP08]], [[risk:MCP09]], and [[risk:MCP10]], and excludes [[risk:MCP01]], [[risk:MCP04]], [[risk:MCP05]], and [[risk:MCP07]]. It does not inspect tool results. Separately, the [Model Context Protocol (MCP) specification 2026-07-28 tools page](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) requires MCP clients to consider tool annotations untrusted unless they come from trusted servers.
- **[MCPS, or MCP Secure](https://github.com/OWASP/www-project-mcp-top-10/blob/165fe0f/2025/recommended-controls/MCPS-Cryptographic-Security-Layer.md)** was merged on 2026-04-14. It is an open-source cryptographic envelope around JSON-RPC contributed by a single vendor, CyberSecAI Ltd. It defines ECDSA P-256 agent passports, signed messages, signed tool definitions with schema-hash pinning, trust levels L0 to L4, and a self-hostable trust authority. Its Specification Enhancement Proposal (SEP), [SEP-2395](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2395), was closed unmerged on 2026-03-15, so MCPS is not part of the MCP specification. The upstream document maps it to [[risk:MCP01]] through [[risk:MCP04]] and [[risk:MCP06]] through [[risk:MCP09]], and states that it does not address [[risk:MCP05]] or [[risk:MCP10]].

