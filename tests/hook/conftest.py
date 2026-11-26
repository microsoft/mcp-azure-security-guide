"""Fixtures for the guide hook tests: small data files checked by the real schemas, the real partials,
and a page pipeline that runs expand, Python-Markdown, and decorate the way the MkDocs hook does."""

from __future__ import annotations

import copy
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import markdown
import material
import pytest
import yaml
from pymdownx.slugs import slugify
from selectolax.lexbor import LexborHTMLParser

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hooks"))

from guide_lib.context import Context, PageContext, Site  # noqa: E402
from guide_lib.data import Guide, load_guide  # noqa: E402
from guide_lib.decorate import decorate  # noqa: E402
from guide_lib.render import icon_lookup, renderer  # noqa: E402
from guide_lib.source import expand, scan_page  # noqa: E402

SCHEMAS = ROOT / "schema"
PARTIALS = ROOT / "overrides" / "partials" / "guide"
ICONS = Path(material.__file__).parent / "templates" / ".icons" / "material"
# The Markdown extensions mkdocs.yml enables, with the same tab slugs.
EXTENSIONS = ["admonition", "attr_list", "tables", "md_in_html", "pymdownx.superfences", "pymdownx.details", "toc", "pymdownx.tabbed", "pymdownx.tasklist"]
EXTENSION_CONFIGS = {"toc": {"permalink": True}, "pymdownx.tasklist": {"custom_checkbox": True}, "pymdownx.tabbed": {"alternate_style": True, "slugify": slugify(case="lower")}}

DATA = {
    "risks": {
        "edition": "2025",
        "coverage_levels": [
            {"id": "full", "label": "Full", "definition": "Services cover the risk."},
            {"id": "partial", "label": "Partial", "definition": "Services cover part of the risk."},
            {"id": "new", "label": "New guidance", "definition": "No service covers the risk."},
        ],
        "risks": [
            {
                "id": "MCP03",
                "owasp_id": "MCP03:2025",
                "title": "Tool Poisoning",
                "page": "mcp/mcp03.md",
                "icon": "biohazard",
                "coverage": "partial",
                "summary": "Hidden instructions in tool descriptions steer the assistant.",
                "services": ["apim"],
                "related": ["MCP04"],
                "crosswalk": {
                    "llm2025": {"primary": ["LLM01"]},
                    "asi2026": {"primary": [], "secondary": ["ASI01"]},
                },
                "crosswalk_rationale": "Poisoned descriptions are prompt injection.",
                "incidents": ["inspector-rce", "poisoning-poc"],
                "legacy_coverage_slug": "azure-implementation-partial",
            },
            {
                "id": "MCP04",
                "owasp_id": "MCP04:2025",
                "title": "Software Supply Chain Attacks",
                "page": "mcp/mcp04.md",
                "icon": "package-variant-closed",
                "coverage": "full",
                "summary": "Tampered packages run inside the server.",
                "services": ["apim"],
                "related": ["MCP03"],
                "crosswalk": {"llm2025": {"primary": ["LLM03"]}, "asi2026": {"primary": ["ASI04"]}},
                "crosswalk_rationale": "Dependencies are supply chain.",
                "incidents": [],
                "legacy_coverage_slug": "azure-implementation-full",
            },
        ],
    },
    "azure_services": {
        "statuses": [
            {"id": "ga", "label": "Generally available"},
            {"id": "preview", "label": "Preview"},
            {"id": "unverified", "label": "Not yet verified"},
        ],
        "services": [
            {
                "id": "apim",
                "name": "Azure API Management",
                "short": "API Management",
                "url": "https://learn.microsoft.com/azure/api-management/",
                "category": "gateway",
            }
        ],
        "capabilities": [
            {
                "id": "apim-mcp",
                "service": "apim",
                "name": "MCP server support",
                "status": "preview",
                "checked": "2026-11-26",
                "source": "https://learn.microsoft.com/azure/api-management/mcp-server-overview",
            }
        ],
    },
    "frameworks": {
        "frameworks": [
            {
                "id": "llm2025",
                "name": "OWASP Top 10 for LLM Applications 2025",
                "short": "LLM 2025",
                "url": "https://genai.owasp.org/llm-top-10/",
                "items": [
                    {"id": "LLM01", "name": "Prompt Injection", "url": "https://genai.owasp.org/llmrisk/llm01/"},
                    {"id": "LLM03", "name": "Supply Chain", "url": "https://genai.owasp.org/llmrisk/llm03/"},
                ],
            },
            {
                "id": "asi2026",
                "name": "OWASP Top 10 for Agentic Applications 2026",
                "short": "Agentic 2026",
                "url": "https://genai.owasp.org/agentic/",
                "items": [
                    {"id": "ASI01", "name": "Agent Goal Hijack", "url": "https://genai.owasp.org/asi01/"},
                    {"id": "ASI04", "name": "Agentic Supply Chain", "url": "https://genai.owasp.org/asi04/"},
                ],
            },
        ]
    },
    "incidents": {
        "incidents": [
            {
                "id": "inspector-rce",
                "title": "Inspector proxy RCE",
                "date": "2025-06-13",
                "kind": "client-bug",
                "evidence": "disclosed",
                "summary": "A web page could run commands through the local proxy.",
                "risks": ["MCP03"],
                "sources": [{"label": "Advisory", "url": "https://github.com/advisories/GHSA-1"}],
            },
            {
                "id": "poisoning-poc",
                "title": "Tool poisoning proof of concept",
                "date": "2025-04-01",
                "kind": "research",
                "evidence": "research",
                "summary": "Researchers hid instructions in a tool description.",
                "risks": ["MCP03"],
                "sources": [{"label": "Report", "url": "https://example.com/report"}],
            },
        ]
    },
    "sherpa": {
        "site_url": "https://azure-samples.github.io/sherpa/",
        "protocol_note": "Lab scripts send an older protocol version.",
        "camps": [
            {
                "id": "camp-3",
                "title": "Camp 3: Input and Output Security",
                "url": "https://azure-samples.github.io/sherpa/camps/camp3/",
                "covers": [{"risk": "MCP03", "lab": False}],
            },
            {
                "id": "camp-4",
                "title": "Camp 4: Monitoring",
                "url": "https://azure-samples.github.io/sherpa/camps/camp4/",
                "covers": [{"risk": "MCP04", "lab": True}],
            },
        ],
    },
    "journey": {
        "adoption": [
            {"id": "when", "label": "When", "page": "adoption/when.md"},
            {"id": "build", "label": "Build", "page": "adoption/build.md"},
            {"id": "deploy", "label": "Deploy", "page": "adoption/deploy.md"},
        ],
        "reader_paths": [
            {
                "id": "security-reviewer",
                "label": "Security reviewer",
                "question": "What do I check?",
                "steps": ["adoption/when.md", "adoption/build.md", "adoption/deploy.md", "mcp/mcp03.md", "mcp/mcp04.md"],
                "end": {"label": "Browse the risks", "page": "mcp/index.md"},
            }
        ],
    },
    "moved_anchors": {"index.md#owasp-mcp-top-10": "mcp/index.md#the-risks"},
}

# Markdown of every page in the fixture site. Reading times: 450 words is 3 minutes at 200 words per minute.
PAGES = {
    "index.md": "# Home\n\nWelcome.\n",
    "start/index.md": "# Start here\n\n<!-- guide:reader-paths -->\n",
    "mcp/index.md": "# The risks\n\n<!-- guide:risk-matrix -->\n",
    "mcp/crosswalk.md": "# Crosswalk\n\n<!-- guide:crosswalk -->\n",
    "mcp/incidents.md": "# Incidents\n\n<!-- guide:incidents -->\n",
    "adoption/when.md": "# When to use MCP\n\n" + "word " * 450 + "\n",
    "adoption/build.md": "# Build\n\n" + "word " * 100 + "\n\n```python\n" + "code " * 1000 + "\n```\n",
    "adoption/deploy.md": "# Deploy\n\nShort.\n",
    "mcp/mcp03.md": "# MCP03: Tool Poisoning\n\nBody.\n",
    "mcp/mcp04.md": "# MCP04: Software Supply Chain Attacks\n\nBody.\n",
}


def fake_link(path: str, fragment: str = "") -> str:
    """Stand-in for MkDocs URLs: mcp/mcp03.md becomes /mcp/mcp03/."""
    url = "/" + path.removesuffix(".md").removesuffix("index") + ("/" if path.endswith(".md") else "")
    return url.replace("//", "/") + (f"#{fragment}" if fragment else "")


@dataclass
class GuideSite:
    data: dict
    tmp: Path

    def guide(self) -> Guide:
        """Write the data files and load them through the real schemas and reference checks."""
        folder = self.tmp / "data"
        folder.mkdir(exist_ok=True)
        for name, content in self.data.items():
            (folder / f"{name}.yml").write_text(yaml.safe_dump(content, sort_keys=False), encoding="utf-8")
        return load_guide(
            folder, SCHEMAS, page_exists=lambda path: path in PAGES, icon_exists=lambda name: (ICONS / f"{name}.svg").is_file()
        )

    def page(
        self,
        body: str,
        meta: dict | None = None,
        src_uri: str = "demo.md",
        section: str | None = None,
        asset: Callable[[str], Path | None] = lambda src: None,
        extra_pages: dict[str, str] | None = None,
        off_nav: tuple[str, ...] = (),
    ) -> LexborHTMLParser:
        """Run one page through expand, Python-Markdown, and decorate, and parse the result."""
        guide = self.guide()
        texts = {**PAGES, **(extra_pages or {}), src_uri: body}
        site = Site({path: scan_page({}, text) for path, text in texts.items()}, nav=frozenset(texts) - frozenset(off_nav))
        ctx = Context(
            guide=guide,
            site=site,
            page=PageContext(src_uri=src_uri, meta=meta or {}, section=section, link=fake_link),
            render=renderer(PARTIALS, icon_lookup(ICONS)),
            docs_dir=self.tmp,
        )
        expansion = expand(body, ctx)
        html = markdown.markdown(expansion.markdown, extensions=EXTENSIONS, extension_configs=EXTENSION_CONFIGS)
        return LexborHTMLParser(decorate(html, ctx, expansion.placeholders, asset))


@pytest.fixture
def site(tmp_path: Path) -> GuideSite:
    return GuideSite(copy.deepcopy(DATA), tmp_path)
