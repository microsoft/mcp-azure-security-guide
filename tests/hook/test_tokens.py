from __future__ import annotations

import pytest

from guide_lib import GuideError


def text(node) -> str:
    return " ".join(node.text().split())


def hover_card(trigger):
    """The card a hover card trigger opens, checked against its trigger's popovertarget and aria-describedby."""
    card = trigger.next
    assert trigger.tag == "button" and trigger.attributes["type"] == "button"
    assert "popover" in card.attributes
    assert trigger.attributes["popovertarget"] == trigger.attributes["aria-describedby"] == card.attributes["id"]
    return card


def without_cards(node) -> str:
    for card in node.css(".g-hovercard"):
        card.decompose()
    return text(node)


def test_capability_token_shows_service_capability_and_status_from_data(site):
    page = site.page("Expose it with [[cap:apim-mcp]] today.\n")

    cap = page.css_first("p .g-cap")
    assert text(cap.css_first(".g-cap__service")) == "API Management"
    assert cap.css_first("a.g-cap__service").attributes["href"] == "https://learn.microsoft.com/azure/api-management/"
    assert text(cap.css_first(".g-cap__name")) == "MCP server support"
    card = hover_card(cap.css_first(".g-badge__label"))
    assert text(card) == "Checked 2026-11-26 · Source page"
    assert card.css_first("a").attributes["href"] == "https://learn.microsoft.com/azure/api-management/mcp-server-overview"
    assert without_cards(page.css_first("p")) == "Expose it with API Management MCP server support Preview today."


def test_capability_note_appears_only_in_the_badges_hover_card(site):
    site.data["azure_services"]["capabilities"][0]["note"] = "Needs the v2 tiers."

    page = site.page("Expose it with [[cap:apim-mcp]] today.\n")

    assert text(hover_card(page.css_first(".g-badge__label"))) == "Checked 2026-11-26 · Source page Needs the v2 tiers."
    assert without_cards(page.css_first("p")) == "Expose it with API Management MCP server support Preview today."


def test_each_hover_card_on_a_page_gets_its_own_id(site):
    page = site.page("First [[cap:apim-mcp]].\n\n| Control | Capability |\n|---|---|\n| Gateway | [[cap:apim-mcp]] |\n")

    ids = [hover_card(trigger).attributes["id"] for trigger in page.css(".g-hovercard__trigger")]
    assert len(ids) == 2
    assert len(set(ids)) == 2


def test_capnote_token_puts_the_note_in_a_table_cell_as_plain_text(site):
    site.data["azure_services"]["capabilities"][0]["note"] = "Needs the v2 tiers & a VNet."

    page = site.page("| Capability | Note |\n|---|---|\n| [[cap:apim-mcp]] | [[capnote:apim-mcp]] |\n")

    note = page.css("td")[1]
    assert text(note) == "Needs the v2 tiers & a VNet."
    assert not list(note.iter())


def test_capnote_token_fails_for_a_capability_without_a_note(site):
    with pytest.raises(GuideError, match="apim-mcp"):
        site.page("| Capability | Note |\n|---|---|\n| [[cap:apim-mcp]] | [[capnote:apim-mcp]] |\n")


def test_changing_a_status_in_data_changes_every_badge(site):
    before = site.page("[[status:apim-mcp]]\n").css_first(".g-badge")
    site.data["azure_services"]["capabilities"][0].update(status="ga", checked="2026-12-01")
    after = site.page("[[status:apim-mcp]]\n").css_first(".g-badge")

    assert "g-badge--preview" in before.attributes["class"]
    assert "g-badge--ga" in after.attributes["class"]
    assert text(after.css_first(".g-badge__label")) == "Generally available"
    assert text(after.css_first(".g-hovercard time")) == "2026-12-01"


def test_service_and_risk_tokens_link_to_their_pages(site):
    page = site.page("See [[svc:apim]] and [[risk:MCP04]].\n")

    service, risk = page.css("p a")
    assert service.attributes["href"] == "https://learn.microsoft.com/azure/api-management/"
    assert risk.attributes["href"] == "/mcp/mcp04/"
    assert text(risk) == "MCP04 Software Supply Chain Attacks"


def test_tokens_work_in_table_cells(site):
    page = site.page("| Control | Status |\n|---|---|\n| Gateway | [[status:apim-mcp]] |\n")

    cell = page.css("td")[1]
    assert text(hover_card(cell.css_first(".g-badge__label"))) == "Checked 2026-11-26 · Source page"
    assert without_cards(cell) == "Preview"


@pytest.mark.parametrize("body", ["Related risks: [[risk:MCP03]] [[risk:MCP04]]\n", "- [[svc:apim]]  [[cap:apim-mcp]]\n"])
def test_references_in_a_row_without_a_separator_fail_with_a_message(site, body):
    # Plain links in a row read as one long link, so the build asks for a comma between them.
    with pytest.raises(GuideError, match="comma"):
        site.page(body)


def test_references_in_a_row_with_commas_render_as_separate_links(site):
    page = site.page("Related risks: [[risk:MCP03]], [[risk:MCP04]]\n")

    assert len(page.css("p a")) == 2
    assert ", MCP04" in text(page.css_first("p"))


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

    assert text(page.css_first(".g-badge__label")) == "Preview"


def test_marker_inside_an_admonition_renders_inside_it(site):
    body = '# MCP03\n\n!!! attack "A scenario"\n\n    The story.\n\n    <!-- guide:seen-in-production -->\n\nAfter.\n'

    page = site.page(body, meta={"risk": "MCP03"}, src_uri="mcp/mcp03.md")

    seen = page.css_first(".admonition.attack .g-seen")
    assert seen is not None
    assert [link.attributes["href"] for link in seen.css("a")] == [
        "/mcp/incidents/#inspector-rce",
        "/mcp/incidents/#poisoning-poc",
    ]
    assert text(seen) == (
        "Documented cases: Inspector proxy RCE (disclosed vulnerability); "
        "Tool poisoning proof of concept (research proof of concept)"
    )


def test_marker_must_be_alone_on_its_line(site):
    with pytest.raises(GuideError, match="alone on its line"):
        site.page("Text <!-- guide:risk-grid --> more text.\n")


def test_tokens_are_refused_in_headings(site):
    with pytest.raises(GuideError, match="headings"):
        site.page("## Use [[svc:apim]]\n")


def test_stub_marker_is_kept_as_a_comment(site):
    page = site.page("# Draft\n\n<!-- guide:stub -->\n")

    assert "<!-- guide:stub -->" in page.html
