from __future__ import annotations

import pytest

from guide_lib import GuideError


def text(node) -> str:
    return " ".join(node.text().split())


def cards(page) -> list[tuple[str, str]]:
    """Each hover card trigger's text and the text of the card its popovertarget and aria-describedby name."""
    found = []
    for trigger in page.css(".g-hovercard__trigger"):
        card = page.css_first(f"#{trigger.attributes['popovertarget']}")
        assert trigger.tag == "button" and "popover" in card.attributes
        assert trigger.attributes["aria-describedby"] == card.attributes["id"]
        found.append((text(trigger), text(card)))
    return found


def without_cards(node) -> str:
    for card in node.css(".g-hovercard"):
        card.decompose()
    return text(node)


def test_first_use_of_an_abbreviation_opens_its_expansion_and_later_uses_are_plain_text(site):
    page = site.page("Use PKCE. Repeat PKCE.\n")

    assert cards(page) == [("PKCE", "Proof Key for Code Exchange")]
    assert without_cards(page.css_first("p")) == "Use PKCE. Repeat PKCE."
    assert not page.css("abbr, [title]")


def test_abbreviations_in_headings_and_links_stay_plain_text(site):
    page = site.page("## PKCE in short\n\nSee [PKCE flows](https://example.com).\n\nThen PKCE.\n")

    assert cards(page) == [("PKCE", "Proof Key for Code Exchange")]
    assert page.css_first("p .g-hovercard__trigger")
    assert text(page.css_first("p a")) == "PKCE flows"
    assert not page.css("abbr")


@pytest.mark.parametrize(
    "markdown",
    [
        "Proof Key for Code Exchange (PKCE) binds the code. Then PKCE.\n\nLater PKCE.\n",
        "- Use PKCE (Proof Key for Code Exchange). Then PKCE.\n\nLater PKCE.\n",
        "Grant the On-Behalf-Of (OBO) flow.\n\nLater OBO.\n",
        "## Proof Key for Code Exchange (PKCE)\n\nUse PKCE.\n",
    ],
    ids=["expansion before", "expansion after in a list item", "expansion worded apart", "heading defines it"],
)
def test_a_term_spelled_out_in_its_block_counts_as_its_first_use_and_gets_no_card(site, markdown):
    page = site.page(markdown)

    assert cards(page) == []


def test_a_term_spelled_out_only_in_a_later_block_keeps_its_card_on_the_first_use(site):
    page = site.page("Use PKCE.\n\nProof Key for Code Exchange (PKCE) binds the code.\n")

    assert cards(page) == [("PKCE", "Proof Key for Code Exchange")]


@pytest.mark.parametrize(
    "markdown, run",
    [
        ("Send the code (with PKCE), then the token.\n", "PKCE),"),
        ("Keep an [opaque state handle]^[A value that only the server reads.]. Then stop.\n", "opaque state handle."),
        ("Use PKCE and stop.\n", "PKCE"),
        ("Front it with [[cap:apim-mcp]], then log.\n", "Preview,"),
        ("Its status is [[status:apim-mcp]].\n", "Preview."),
    ],
)
def test_a_card_its_trigger_and_the_closing_punctuation_after_it_form_one_unbreakable_run(site, markdown, run):
    page = site.page(markdown)
    runs = page.css("p .g-hovercard__run")

    assert len(runs) == 1 and runs[0].css_first(".g-hovercard__trigger") and runs[0].css_first(".g-hovercard")
    assert without_cards(runs[0]) == run


def test_markdown_hover_card_becomes_a_trigger_and_its_card(site):
    page = site.page("An [opaque state handle]^[A value that only the server reads.] carries state.\n")

    assert cards(page) == [("opaque state handle", "A value that only the server reads.")]
    assert without_cards(page.css_first("p")) == "An opaque state handle carries state."
    assert not page.css(".hover-card, .hover-card-trigger")


def test_block_hover_card_fails_with_a_message(site):
    with pytest.raises(GuideError, match=r"\[trigger\]\^\[card text\]"):
        site.page("See the [handle]^[#handle].\n\n/// hover-card | handle\nA value that only the server reads.\n///\n")
