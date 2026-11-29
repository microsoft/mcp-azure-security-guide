from __future__ import annotations

import json

import pytest
from PIL import Image
from selectolax.lexbor import LexborHTMLParser

from conftest import ICONS, PARTIALS
from guide_lib import GuideError
from guide_lib.render import icon_lookup, renderer


def text(node) -> str:
    return " ".join(node.text().split())


def test_risk_banner_wraps_the_h1_keeps_its_id_and_carries_the_legacy_coverage_id(site):
    page = site.page("# MCP03: Tool Poisoning\n\nBody.\n", meta={"risk": "MCP03"}, src_uri="mcp/mcp03.md", section="OWASP MCP Top 10")

    banner = page.css_first("header.g-banner.g-banner--risk")
    assert banner.css_first("h1").attributes["id"] == "mcp03-tool-poisoning"
    assert len(page.css("h1")) == 1
    assert text(banner.css_first(".g-banner__eyebrow")) == "OWASP MCP Top 10"
    assert text(banner.css_first(".g-banner__summary")) == "Hidden instructions in tool descriptions steer the assistant."
    coverage = banner.css_first(".g-banner__meta #azure-implementation-partial")
    assert "g-badge--partial" in coverage.attributes["class"]
    assert text(coverage) == "Partial"
    assert "MCP03:2025" in [text(item) for item in banner.css(".g-banner__meta li")]
    assert banner.css_first(".g-banner__icon").attributes["aria-hidden"] == "true"
    assert banner.css_first(".g-banner__icon svg") is not None


def test_risk_page_that_still_has_the_old_coverage_heading_fails(site):
    body = "# MCP03: Tool Poisoning\n\n### Azure Implementation: PARTIAL\n"

    with pytest.raises(GuideError, match="azure-implementation-partial"):
        site.page(body, meta={"risk": "MCP03"}, src_uri="mcp/mcp03.md")


def test_page_without_front_matter_keeps_its_plain_h1(site):
    page = site.page("# Old page\n\nBody.\n")

    assert page.css_first("header.g-banner") is None
    assert page.css_first("h1").attributes["id"] == "old-page"


def test_adoption_banner_uses_the_front_matter_summary(site):
    page = site.page("# Build\n", meta={"summary": "Build servers that hold up.", "journey": "build"}, src_uri="adoption/build.md")

    banner = page.css_first("header.g-banner.g-banner--adoption")
    assert text(banner.css_first(".g-banner__summary")) == "Build servers that hold up."
    assert banner.css_first(".g-banner__meta") is None


def test_images_get_lazy_loading_and_their_real_dimensions(site, tmp_path):
    Image.new("RGB", (30, 20)).save(tmp_path / "photo.png")
    (tmp_path / "chart.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80"/>', encoding="utf-8")
    files = {"photo.png": tmp_path / "photo.png", "chart.svg": tmp_path / "chart.svg"}

    page = site.page("![A photo](photo.png)\n\n![A chart](chart.svg)\n", asset=files.get)

    photo, chart = page.css("img")
    assert (photo.attributes["width"], photo.attributes["height"]) == ("30", "20")
    assert (chart.attributes["width"], chart.attributes["height"]) == ("120", "80")
    assert photo.attributes["loading"] == "lazy"
    assert photo.attributes["decoding"] == "async"


def test_journey_marks_the_current_step_and_the_steps_before_it(site):
    page = site.page("# Build\n\n<!-- guide:journey -->\n", meta={"summary": "Build.", "journey": "build"}, src_uri="adoption/build.md")

    nav = page.css_first("nav.g-journey")
    assert nav.attributes["aria-label"] == "Adoption journey"
    steps = nav.css("ol > li")
    assert [step.attributes["class"] for step in steps] == [
        "g-journey__step g-journey__step--done",
        "g-journey__step g-journey__step--current",
        "g-journey__step",
    ]
    assert [step.css_first("a").attributes.get("aria-current") for step in steps] == [None, "step", None]
    bar = nav.css_first(".g-journey__bar")
    assert (bar.attributes["aria-valuenow"], bar.attributes["aria-valuemax"]) == ("2", "3")
    assert bar.attributes["aria-valuetext"] == "Step 2 of 3: Build"


def test_journey_without_a_current_step_marks_none(site):
    nav = site.page("<!-- guide:journey -->\n").css_first("nav.g-journey")

    assert not nav.css("[aria-current]")
    assert nav.css_first(".g-journey__bar") is None


def test_reader_paths_list_each_step_with_its_computed_reading_time(site):
    page = site.page("# Start here\n\n<!-- guide:reader-paths -->\n", src_uri="start/index.md")

    steps = [text(item) for item in page.css(".tabbed-content li")]
    assert steps[0] == "When to use MCP · 3-minute read"
    assert steps[1] == "Build · 1-minute read"
    assert page.css_first(".tabbed-content li a").attributes["href"] == "../adoption/when.md"
    assert page.css_first(".tabbed-content a.button.primary").attributes["href"] == "../mcp/index.md"


def test_path_cards_link_to_the_reader_path_tabs(site):
    start = site.page("# Start here\n\n<!-- guide:reader-paths -->\n", src_uri="start/index.md")
    tab_ids = {node.attributes["id"] for node in start.css(".tabbed-set > input")}

    cards = site.page("<!-- guide:path-cards -->\n", src_uri="index.md").css("li.g-path-card")

    hrefs = [card.css_first("a.g-path-card__link").attributes["href"] for card in cards]
    assert hrefs == ["/start/#security-reviewer"]
    assert hrefs[0].partition("#")[2] in tab_ids


@pytest.mark.parametrize(
    ("risk", "state", "camps"),
    [("MCP04", "full", ["Camp 4: Monitoring"]), ("MCP03", "partial", ["Camp 3: Input and Output Security"])],
)
def test_hands_on_callout_reflects_lab_coverage(site, risk, state, camps):
    page = site.page(f"# {risk}\n\n<!-- guide:hands-on -->\n", meta={"risk": risk}, src_uri=f"mcp/{risk.lower()}.md")

    aside = page.css_first("aside.g-handson")
    assert f"g-handson--{state}" in aside.attributes["class"]
    assert [text(chip) for chip in aside.css("a.g-chip--camp")] == camps


def test_hands_on_callout_without_any_camp(site):
    site.data["sherpa"]["camps"][1]["covers"] = []

    page = site.page("# MCP04\n\n<!-- guide:hands-on -->\n", meta={"risk": "MCP04"}, src_uri="mcp/mcp04.md")
    aside = page.css_first("aside.g-handson")

    assert "g-handson--none" in aside.attributes["class"]
    assert not aside.css(".g-chip")


def test_next_steps_list_related_risks_and_crosswalk_ids_under_labels_that_link_their_tables(site):
    # MCP03 is off the nav here, so the pager under MCP04 does not link it and its chip stays.
    page = site.page(
        "# MCP04\n\n<!-- guide:next-steps -->\n", meta={"risk": "MCP04"}, src_uri="mcp/mcp04.md", off_nav=("mcp/mcp03.md",)
    )
    nav = page.css_first("nav.g-next")

    assert nav.attributes["aria-label"] == "Related pages"
    assert [chip.attributes["href"] for chip in nav.css(".g-next__risks a.g-chip--risk")] == ["/mcp/mcp03/"]
    # Each label links the whole table its row comes from: the risk matrix on the hub page, and the crosswalk.
    assert [text(label) for label in nav.css("dt")] == ["Related risks", "Crosswalk"]
    assert [link.attributes["href"] for link in nav.css("dt > a")] == ["/mcp/#risk-matrix", "/mcp/crosswalk/"]
    assert [(text(link), link.attributes["href"]) for link in nav.css(".g-next__crosswalk dd a")] == [
        ("LLM03:2025", "https://genai.owasp.org/llmrisk/llm03/"),
        ("ASI04:2026", "https://genai.owasp.org/asi04/"),
    ]
    hrefs = [link.attributes["href"] for link in nav.css("a")]
    assert not [href for href in hrefs if href.startswith("/mcp/incidents/") or href == "/mcp/"], hrefs


def test_next_steps_leave_out_the_related_risks_the_pager_links(site):
    before = site.page("# MCP03\n\n<!-- guide:next-steps -->\n", meta={"risk": "MCP03"}, src_uri="mcp/mcp03.md")
    after = site.page("# MCP04\n\n<!-- guide:next-steps -->\n", meta={"risk": "MCP04"}, src_uri="mcp/mcp04.md")

    assert [risk["related"] for risk in site.data["risks"]["risks"]] == [["MCP04"], ["MCP03"]]
    for page in (before, after):
        assert page.css_first("nav.g-next .g-next__risks") is None
        assert page.css_first("nav.g-next .g-next__crosswalk") is not None


def test_risk_only_markers_fail_on_other_pages(site):
    with pytest.raises(GuideError, match="risk page"):
        site.page("<!-- guide:next-steps -->\n")


def test_risk_cards_link_their_title_and_show_summary_coverage_and_icon_but_no_services(site):
    risks = site.data["risks"]["risks"]
    labels = {level["id"]: level["label"] for level in site.data["risks"]["coverage_levels"]}
    services = {service["id"]: service["short"] for service in site.data["azure_services"]["services"]}
    icon = icon_lookup(ICONS)

    cards = site.page("<!-- guide:risk-grid -->\n", src_uri="index.md").css("li.g-risk-card")

    assert len(cards) == len(risks)
    for card, risk, href in zip(cards, risks, ["/mcp/mcp03/", "/mcp/mcp04/"]):
        assert [(text(link), link.attributes["href"]) for link in card.css("a")] == [(risk["title"], href)]
        shown = text(card)
        assert risk["id"] in shown
        assert risk["summary"] in shown
        assert labels[risk["coverage"]] in shown
        assert f"g-risk-card--{risk['coverage']}" in card.attributes["class"].split()
        assert not [services[service] for service in risk["services"] if services[service] in shown]
        drawn = card.css_first("svg path").attributes["d"]
        assert drawn == LexborHTMLParser(icon(risk["icon"])).css_first("path").attributes["d"]
        assert card.css_first("svg").parent.attributes["aria-hidden"] == "true"


def test_crosswalk_qualifies_ids_by_year_and_says_when_nothing_matches(site):
    rows = site.page("<!-- guide:crosswalk -->\n", src_uri="mcp/crosswalk.md").css("table.g-table--crosswalk tbody tr")

    cells = rows[0].css("td")
    assert text(cells[0]) == "LLM01:2025 Prompt Injection"
    assert text(cells[1]) == "No direct match Secondary: ASI01:2026 Agent Goal Hijack"


def test_service_catalog_shows_capability_notes_as_visible_text(site):
    site.data["azure_services"]["capabilities"][0]["note"] = "Needs the v2 tiers."

    section = site.page("<!-- guide:service-catalog -->\n").css_first("section.g-service")

    assert "Needs the v2 tiers." in text(section)
    card = section.css_first(".g-hovercard")
    assert text(card) == "Checked 2026-11-26 · Source page"


def test_service_catalog_gives_each_service_a_heading_and_the_pages_that_cover_it(site):
    page = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md")

    assert [text(h2).removesuffix("¶") for h2 in page.css("h2")] == ["Gateways"]
    heading = page.css_first("section.g-service h3#apim.g-service__title")
    assert text(heading).removesuffix("¶") == "Azure API Management"
    covered = page.css_first("section.g-service .g-service__pages")
    assert [chip.attributes["href"] for chip in covered.css("a.g-chip--risk")] == ["/mcp/mcp03/", "/mcp/mcp04/"]
    assert text(page.css_first(".g-service__capabilities li .g-cap__name")) == "MCP server support"


def test_service_catalog_counts_a_page_that_cites_a_capability_as_covering_its_service(site):
    page = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md", extra_pages={"adoption/deploy.md": "# Deploy\n\nUse [[cap:apim-mcp]].\n"})

    links = page.css(".g-service__pages a:not(.g-chip)")
    assert [(text(link), link.attributes["href"]) for link in links] == [("Deploy", "/adoption/deploy/")]


def test_camp_map_separates_labs_from_mentions_and_ends_with_the_protocol_note(site):
    page = site.page("<!-- guide:camp-map -->\n")

    camp3, camp4 = (row.css("td") for row in page.css("table.g-table--camps tbody tr"))
    assert [text(cell) for cell in camp3] == ["", "MCP03 Tool Poisoning"]
    assert [text(cell) for cell in camp4] == ["MCP04 Software Supply Chain Attacks", ""]
    assert text(page.css_first(".g-table-wrap + p")) == "Lab scripts send an older protocol version."


def test_moved_anchor_keeps_the_old_id_and_maps_it_to_the_new_page(site):
    page = site.page("# Home\n", meta={"summary": "Home."}, src_uri="index.md")

    assert "hidden" in page.css_first("#owasp-mcp-top-10").attributes
    holder = page.css_first("div#guide-moved-anchors")
    assert "hidden" in holder.attributes
    assert json.loads(holder.attributes["data-json"]) == {"owasp-mcp-top-10": "/mcp/#the-risks"}
    assert not page.css("script")


def test_moved_anchor_map_survives_quotes_and_ampersands_in_its_attribute():
    redirects = {"old": "../a'b/?x=1&y=\"2\"#<new>"}

    html = renderer(PARTIALS, icon_lookup(ICONS))("moved-anchors.html", redirects=redirects)

    holder = LexborHTMLParser(html).css_first("div#guide-moved-anchors")
    assert json.loads(holder.attributes["data-json"]) == redirects


def test_incident_cards_show_kind_and_evidence(site):
    page = site.page("<!-- guide:incidents -->\n", src_uri="mcp/incidents.md")

    meta = [text(card.css_first(".g-incident__meta")) for card in page.css("article.g-incident")]
    assert meta[0].startswith("2025-06-13 · Client bug · Disclosed vulnerability")
    assert meta[1].startswith("2025-04-01 · Research proof of concept")


def test_incident_titles_are_headings_that_other_pages_can_link_to(site):
    site.data["incidents"]["incidents"][0]["title"] = "Inspector *proxy* RCE [CVE-1] #2"

    page = site.page("<!-- guide:incidents -->\n", src_uri="mcp/incidents.md")

    heading = page.css_first("article.g-incident h3#inspector-rce.g-incident__title")
    assert heading.css_first("a.headerlink").attributes["href"] == "#inspector-rce"
    assert text(heading).removesuffix("¶") == "Inspector *proxy* RCE [CVE-1] #2"
    assert [h3.attributes["id"] for h3 in page.css("h3")] == ["inspector-rce", "poisoning-poc"]
    assert not page.css("article[id]")


def test_incident_cards_list_their_controls_as_capabilities(site):
    site.data["incidents"]["incidents"][0]["controls"] = ["apim-mcp"]

    page = site.page("<!-- guide:incidents -->\n", src_uri="mcp/incidents.md")

    first, second = page.css("article.g-incident")
    capability = first.css_first(".g-incident__controls .g-cap")
    assert text(capability.css_first(".g-cap__service")) == "API Management"
    assert text(capability.css_first(".g-cap__name")) == "MCP server support"
    assert second.css_first(".g-incident__controls") is None


def test_diagram_inlines_both_layouts_with_a_text_description(site, tmp_path):
    folder = tmp_path / "diagrams"
    folder.mkdir()
    for name in ("flow.svg", "flow.narrow.svg"):
        (folder / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>{name}</title></svg>', encoding="utf-8")
    manifest = {"flow": {"title": "Request flow", "description": "The client calls the gateway."}}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    figure = site.page("<!-- guide:diagram flow -->\n").css_first("figure#diagram-flow.g-diagram")

    assert text(figure.css_first(".g-diagram__art--wide svg title")) == "flow.svg"
    assert text(figure.css_first(".g-diagram__art--narrow svg title")) == "flow.narrow.svg"
    assert text(figure.css_first("figcaption.g-diagram__caption")) == "Request flow"
    assert text(figure.css_first("details.g-diagram__desc summary")) == "Text description"
    assert text(figure.css_first("details.g-diagram__desc p")) == "The client calls the gateway."
    assert figure.css_first("a.g-diagram__open").attributes["href"] == "/diagrams/flow.svg"

    manifest["flow"]["description"] = ""
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(GuideError, match="empty description"):
        site.page("<!-- guide:diagram flow -->\n")


def test_hero_renders_the_home_page_h1_and_actions_without_a_banner(site):
    meta = {
        "summary": "Home.",
        "hero": {
            "title": "Secure MCP on Azure",
            "promise": "Ten risks, mapped to controls.",
            "primary": {"label": "Start here", "page": "start/index.md"},
        },
    }

    page = site.page("<!-- guide:hero -->\n", meta=meta, src_uri="index.md")

    hero = page.css_first("section.g-hero")
    assert hero.attributes["aria-labelledby"] == hero.css_first("h1.g-hero__title").attributes["id"]
    assert page.css_first("header.g-banner") is None
    assert page.css_first(".g-hero__actions a.button.primary").attributes["href"] == "/start/"

def test_checklist_checkboxes_are_named_after_their_items(site):
    page = site.page("- [ ] Verify the `aud` claim on [every request](x.md) & log it\n    - [x] Nested step\n")

    names = [box.attributes.get("aria-label") for box in page.css("li.task-list-item input[type=checkbox]")]
    assert names == ["Verify the aud claim on every request & log it", "Nested step"]


def test_checklist_names_keep_punctuation_next_to_linked_words(site):
    page = site.page("- [ ] Register servers in [API Center](x.md), then [log them](y.md).\n")

    names = [box.attributes.get("aria-label") for box in page.css("li.task-list-item input[type=checkbox]")]
    assert names == ["Register servers in API Center, then log them."]

def test_markdown_partials_print_data_text_as_text(site):
    site.data["incidents"]["incidents"][0]["summary"] = "A <b>proxy</b> ran `code` & *more*."
    site.data["azure_services"]["services"][0]["name"] = "Azure <i>API</i> *Management*"

    incidents = site.page("<!-- guide:incidents -->\n", src_uri="mcp/incidents.md")
    services = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md")

    assert text(incidents.css_first(".g-incident__summary")) == "A <b>proxy</b> ran `code` & *more*."
    assert not incidents.css(".g-incident__summary :is(b, code, em)")
    assert text(services.css_first("h3.g-service__title")).removesuffix("¶") == "Azure <i>API</i> *Management*"
    assert not services.css("h3.g-service__title :is(i, em)")

def test_capability_names_link_to_the_source_of_their_status(site):
    source = site.data["azure_services"]["capabilities"][0]["source"]

    chip = site.page("Use [[cap:apim-mcp]].\n").css_first(".g-cap a.g-cap__name")
    listed = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md").css_first(".g-service__capabilities a.g-cap__name")

    assert chip.attributes["href"] == source
    assert listed.attributes["href"] == source


def test_service_headings_start_with_a_capital_letter(site):
    site.data["azure_services"]["services"][0]["name"] = "managed identities for Azure resources"

    heading = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md").css_first("h3.g-service__title")

    assert text(heading).removesuffix("¶") == "Managed identities for Azure resources"

def test_service_catalog_lists_only_nav_pages_as_covering_a_service(site):
    extra = {"adoption/deploy.md": "# Deploy\n\nUse [[cap:apim-mcp]].\n", "reference/demo.md": "# Demo\n\n[[cap:apim-mcp]]\n"}

    page = site.page("<!-- guide:service-catalog -->\n", src_uri="mcp/services.md", extra_pages=extra, off_nav=("reference/demo.md",))

    assert [text(link) for link in page.css(".g-service__pages a:not(.g-chip)")] == ["Deploy"]
