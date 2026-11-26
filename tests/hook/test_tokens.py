"""Tokens and markers: what a page shows after the hook expands them, and what fails the build."""

from __future__ import annotations

import pytest

from guide_lib import GuideError


def text(node) -> str:
    return " ".join(node.text().split())


def test_capability_token_shows_service_capability_and_status_from_data(site):
    page = site.page("Expose it with [[cap:apim-mcp]] today.\n")

    cap = page.css_first("p .g-cap")
    assert text(cap.css_first(".g-chip--service .g-chip__label")) == "API Management"
    assert cap.css_first("a.g-chip--service").attributes["href"] == "https://learn.microsoft.com/azure/api-management/"
    assert text(cap.css_first(".g-cap__name")) == "MCP server support"
    assert text(cap.css_first(".g-badge")) == "Preview · checked 2026-11-26"


def test_changing_a_status_in_data_changes_every_badge(site):
    before = site.page("[[status:apim-mcp]]\n").css_first(".g-badge")
    site.data["azure_services"]["capabilities"][0].update(status="ga", checked="2026-12-01")
    after = site.page("[[status:apim-mcp]]\n").css_first(".g-badge")

    assert "g-badge--preview" in before.attributes["class"]
    assert "g-badge--ga" in after.attributes["class"]
    assert text(after) == "Generally available · checked 2026-12-01"


def test_capability_note_shows_next_to_the_badge(site):
    site.data["azure_services"]["capabilities"][0]["note"] = "Needs the v2 tiers."

    cap = site.page("[[cap:apim-mcp]]\n").css_first(".g-cap")

    assert text(cap.css_first("small")) == "Needs the v2 tiers."


def test_service_and_risk_tokens_link_to_their_pages(site):
    page = site.page("See [[svc:apim]] and [[risk:MCP04]].\n")

    service, risk = page.css("p a.g-chip")
    assert service.attributes["href"] == "https://learn.microsoft.com/azure/api-management/"
    assert risk.attributes["href"] == "/mcp/mcp04/"
    assert text(risk) == "MCP04 Software Supply Chain Attacks"


def test_tokens_work_in_table_cells(site):
    page = site.page("| Control | Status |\n|---|---|\n| Gateway | [[status:apim-mcp]] |\n")

    assert text(page.css_first("td .g-badge")) == "Preview · checked 2026-11-26"


@pytest.mark.parametrize(
    ("body", "named"),
    [
        ("[[cap:apim-mcp-typo]]\n", "apim-mcp-typo"),
        ("[[svc:no-such-service]]\n", "no-such-service"),
        ("[[risk:MCP11]]\n", "MCP11"),
        ("[[badge:apim-mcp]]\n", "badge"),
        ("<!-- guide:risk-gird -->\n", "risk-gird"),
    ],
)
def test_unknown_ids_kinds_and_markers_fail_with_a_message_naming_them(site, body, named):
    with pytest.raises(GuideError, match=named):
        site.page(body)


def test_tokens_and_markers_inside_code_stay_untouched(site):
    body = (
        "Inline `[[cap:not-a-capability]]` stays.\n\n"
        "```markdown\n<!-- guide:not-a-marker -->\n[[cap:not-a-capability]]\n```\n\n"
        "    ~~~\n    <!-- guide:risk-grid -->\n    ~~~\n"
    )

    page = site.page(body)

    assert text(page.css_first("p code")) == "[[cap:not-a-capability]]"
    code = [text(block) for block in page.css("pre code")]
    assert code[0] == "<!-- guide:not-a-marker --> [[cap:not-a-capability]]"
    assert not page.css(".g-risk-grid")


def test_triple_backticks_inside_a_line_are_inline_code_not_a_fence(site):
    page = site.page("``` [[cap:not-a-capability]] ```\n\n[[status:apim-mcp]]\n")

    assert text(page.css_first(".g-badge")) == "Preview · checked 2026-11-26"


def test_marker_inside_an_admonition_renders_inside_it(site):
    body = '# MCP03\n\n!!! attack "A scenario"\n\n    The story.\n\n    <!-- guide:seen-in-production -->\n\nAfter.\n'

    page = site.page(body, meta={"risk": "MCP03"}, src_uri="mcp/mcp03.md")

    seen = page.css_first(".admonition.attack .g-seen")
    assert seen is not None
    assert [link.attributes["href"] for link in seen.css("a")] == [
        "/mcp/incidents/#inspector-rce",
        "/mcp/incidents/#poisoning-poc",
    ]
    assert "Seen in production: Inspector proxy RCE" in text(seen)
    assert "Shown in research: Tool poisoning proof of concept" in text(seen)


def test_marker_must_be_alone_on_its_line(site):
    with pytest.raises(GuideError, match="alone on its line"):
        site.page("Text <!-- guide:risk-grid --> more text.\n")


def test_tokens_are_refused_in_headings(site):
    with pytest.raises(GuideError, match="headings"):
        site.page("## Use [[svc:apim]]\n")


def test_stub_marker_is_kept_as_a_comment(site):
    page = site.page("# Draft\n\n<!-- guide:stub -->\n")

    assert "<!-- guide:stub -->" in page.html
