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
    assert page.css_first(".g-hovercard__trigger").parent.tag == "p"
    assert text(page.css_first("p a")) == "PKCE flows"
    assert not page.css("abbr")


def test_markdown_hover_card_becomes_a_trigger_and_its_card(site):
    page = site.page("An [opaque state handle]^[A value that only the server reads.] carries state.\n")

    assert cards(page) == [("opaque state handle", "A value that only the server reads.")]
    assert without_cards(page.css_first("p")) == "An opaque state handle carries state."
    assert not page.css(".hover-card, .hover-card-trigger")


def test_block_hover_card_fails_with_a_message(site):
    with pytest.raises(GuideError, match=r"\[trigger\]\^\[card text\]"):
        site.page("See the [handle]^[#handle].\n\n/// hover-card | handle\nA value that only the server reads.\n///\n")
