"""Data and front matter validation: every problem fails loudly and names the file, the entry, and the value."""

from __future__ import annotations

import pytest

from mkdocs.config import load_config

from conftest import ICONS, PAGES, ROOT, SCHEMAS
from guide_lib import GuideError
from guide_lib.data import front_matter_errors, slug


def problems(site) -> str:
    with pytest.raises(GuideError) as error:
        site.guide()
    return str(error.value)


def test_fixture_data_is_valid(site):
    assert list(site.guide().risks) == ["MCP03", "MCP04"]


def test_schema_error_names_the_file_entry_and_value(site):
    site.data["risks"]["risks"][0]["coverage"] = "partal"

    assert "risks.yml: risks[MCP03].coverage: 'partal' is not one of" in problems(site)


def test_misspelled_key_is_refused(site):
    site.data["azure_services"]["capabilities"][0]["sttus"] = "ga"

    assert "capabilities[apim-mcp]" in problems(site)


def test_cross_reference_errors_name_the_entry_and_the_missing_id(site):
    site.data["risks"]["risks"][0]["services"].append("apim2")
    site.data["incidents"]["incidents"][0]["controls"] = ["no-such-capability"]
    site.data["sherpa"]["camps"][0]["covers"].append({"risk": "MCP09", "lab": True})

    report = problems(site)

    assert "risks.yml: risk MCP03: services: no service 'apim2' in azure_services.yml" in report
    assert "incidents.yml: incident inspector-rce: controls: no capability 'no-such-capability' in azure_services.yml" in report
    assert "sherpa.yml: camp camp-3: covers: no risk 'MCP09' in risks.yml" in report


def test_crosswalk_ids_must_exist_in_their_framework_and_cover_every_framework(site):
    site.data["risks"]["risks"][0]["crosswalk"] = {"llm2025": {"primary": ["LLM99"]}}

    report = problems(site)

    assert "crosswalk.llm2025.primary: no item 'LLM99' in llm2025" in report
    assert "crosswalk: no entry for framework 'asi2026'" in report


def test_pages_in_the_data_must_exist(site):
    site.data["journey"]["reader_paths"][0]["end"]["page"] = "start/missing.md"

    assert "journey.yml: reader path security-reviewer: end.page: 'start/missing.md' does not exist" in problems(site)


def test_reader_path_id_must_be_the_slug_of_its_label(site):
    site.data["journey"]["reader_paths"][0]["id"] = "reviewer"

    assert "reader path reviewer: id must be 'security-reviewer', the slug of its label 'Security reviewer'" in problems(site)


def test_incident_evidence_must_be_a_known_level(site):
    site.data["incidents"]["incidents"][0]["evidence"] = "rumour"

    assert "incidents.yml: incidents[inspector-rce].evidence: 'rumour' is not one of" in problems(site)


def test_unknown_icon_fails(site):
    site.data["risks"]["risks"][1]["icon"] = "not-an-mdi-icon"

    assert "risk MCP04: icon: no Material Design icon named 'not-an-mdi-icon'" in problems(site)


def check_front_matter(site, meta: dict, src_uri: str) -> list[str]:
    return front_matter_errors(
        meta,
        src_uri,
        site.guide(),
        SCHEMAS,
        page_exists=lambda path: path in PAGES,
        icon_exists=lambda name: (ICONS / f"{name}.svg").is_file(),
    )


def test_risk_page_front_matter_must_match_risks_yml(site):
    assert check_front_matter(site, {"risk": "MCP03"}, "mcp/mcp03.md") == []
    assert check_front_matter(site, {"risk": "MCP03"}, "mcp/mcp04.md") == [
        "mcp/mcp04.md: front matter: risk: risks.yml gives MCP03 the page mcp/mcp03.md, not this page"
    ]


def test_risk_page_may_not_repeat_facts_from_risks_yml(site):
    errors = check_front_matter(site, {"risk": "MCP03", "summary": "Again."}, "mcp/mcp03.md")

    assert errors == ["mcp/mcp03.md: front matter: summary: not allowed on a risk page; risks.yml holds the summary and icon"]


def test_theme_and_plugin_front_matter_keys_are_allowed(site):
    meta = {
        "summary": "Search tips.",
        "hide": ["toc", "navigation"],
        "search": {"exclude": True},
        "sitemap": False,
        "glightbox": False,
        "title": "Search",
        "description": "Search tips.",
        "status": "new",
    }

    assert check_front_matter(site, meta, "adoption/deploy.md") == []


def test_other_pages_need_a_summary_and_known_references(site):
    assert check_front_matter(site, {"summary": "Build.", "journey": "build"}, "adoption/build.md") == []
    assert check_front_matter(site, {"journey": "build"}, "adoption/build.md") == [
        "adoption/build.md: front matter: top level: 'summary' is a required property"
    ]
    assert check_front_matter(site, {"summary": "Build.", "journey": "shipping"}, "adoption/build.md") == [
        "adoption/build.md: front matter: journey: no adoption step 'shipping' in journey.yml"
    ]

def test_reader_path_ids_use_the_slug_the_start_page_tabs_use():
    tab_slug = load_config(str(ROOT / "mkdocs.yml")).mdx_configs["pymdownx.tabbed"]["slugify"]

    for label in ("Security reviewer", "Ops & SRE: on-call", "Workshop attendee (Camp 3)"):
        assert slug(label, "-") == tab_slug(label, "-")
