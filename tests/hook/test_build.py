from __future__ import annotations

import copy
import json
import subprocess
import sys

import yaml
from PIL import Image
from selectolax.lexbor import LexborHTMLParser

from conftest import DATA, PAGES, ROOT

CHECK_LINKS = ROOT / "tools" / "verify" / "check_links.py"
SITE_URL = "https://microsoft.github.io/mcp-azure-security-guide/"
CONFIG = f"""
site_name: Hook test
repo_url: https://github.com/microsoft/mcp-azure-security-guide
theme:
  name: shadcn
  custom_dir: "{(ROOT / "overrides").as_posix()}"
hooks:
  - "{(ROOT / "hooks" / "guide.py").as_posix()}"
nav:
  - Home: index.md
  - Risks:
      - mcp/index.md
      - mcp/mcp03.md
      - mcp/mcp04.md
markdown_extensions:
  - admonition
  - attr_list
  - md_in_html
  - tables
  - toc
  - pymdownx.superfences
  - pymdownx.tabbed:
      alternate_style: false
      slugify: !!python/object/apply:pymdownx.slugs.slugify
        kwds:
          case: lower
extra:
  guide_site:
    spec_version: "2026-07-28"
    reviewed: "2026-11-26"
    analytics_property: G-TEST
"""


def build(tmp_path, pages: dict[str, str], data: dict = DATA, config: str = CONFIG) -> subprocess.CompletedProcess:
    docs = tmp_path / "docs"
    for path, text in {**PAGES, **pages}.items():
        (docs / path).parent.mkdir(parents=True, exist_ok=True)
        (docs / path).write_text(text, encoding="utf-8")
    (docs / "data").mkdir()
    for name, content in data.items():
        (docs / "data" / f"{name}.yml").write_text(yaml.safe_dump(content), encoding="utf-8")
    Image.new("RGB", (64, 48)).save(docs / "photo.png")
    # The guide's head template preloads this font.
    (docs / "assets" / "fonts").mkdir(parents=True)
    (docs / "assets" / "fonts" / "Geist-Variable.woff2").write_bytes(b"")
    (tmp_path / "properdocs.yml").write_text(config, encoding="utf-8")
    # shadcn dates pages from git history and warns, failing the strict build, when the project has none.
    git = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.com", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run([*git, *args], cwd=tmp_path, check=True, capture_output=True)
    command = [sys.executable, "-m", "properdocs", "build", "--strict", "-f", str(tmp_path / "properdocs.yml")]
    return subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")


def check_links(tmp_path, pages: dict[str, str], data: dict = DATA) -> subprocess.CompletedProcess:
    built = build(tmp_path, pages, data=data, config=CONFIG + f"site_url: {SITE_URL}\n")
    assert built.returncode == 0, built.stderr
    command = [sys.executable, str(CHECK_LINKS), str(tmp_path / "site")]
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")


def test_risk_page_builds_with_relative_links_banner_and_description(tmp_path):
    risk = "---\nrisk: MCP03\n---\n\n# MCP03: Tool Poisoning\n\nSee [[risk:MCP04]] and [[cap:apim-mcp]].\n"
    home = "---\nsummary: The guide home.\nicon: shield-check\n---\n\n# Home\n\n![A photo](photo.png)\n"

    result = build(tmp_path, {"mcp/mcp03.md": risk, "index.md": home})

    assert result.returncode == 0, result.stderr
    page = LexborHTMLParser((tmp_path / "site" / "mcp" / "mcp03" / "index.html").read_text(encoding="utf-8"))
    banner = page.css_first("article header.g-banner.g-banner--risk")
    assert banner.css_first("h1").attributes["id"] == "mcp03-tool-poisoning"
    assert " ".join(banner.css_first(".g-banner__eyebrow").text().split()) == "Risks"
    assert page.css_first("article p a").attributes["href"] == "../mcp04/"
    summary = DATA["risks"]["risks"][0]["summary"]
    assert page.css_first('meta[name="description"]').attributes["content"] == summary
    home_page = LexborHTMLParser((tmp_path / "site" / "index.html").read_text(encoding="utf-8"))
    img = home_page.css_first("article img")
    assert (img.attributes["width"], img.attributes["height"], img.attributes["loading"]) == ("64", "48", "lazy")
    assert home_page.css_first("article .g-banner__icon svg") is not None


def test_pager_reason_and_description_metas_escape_a_summary_with_markup_characters(tmp_path):
    summary = "Tampered <b>packages</b> & \"trusted\" builds run in the server's process."
    data = copy.deepcopy(DATA)
    data["risks"]["risks"][1]["summary"] = summary
    risk = "---\nrisk: MCP04\n---\n\n# MCP04: Software Supply Chain Attacks\n\nBody.\n"

    result = build(tmp_path, {"mcp/mcp04.md": risk}, data=data)

    assert result.returncode == 0, result.stderr
    # The pager under MCP03 gives MCP04's summary as its reason to read on, and MCP04's head describes MCP04 with it.
    before = LexborHTMLParser((tmp_path / "site" / "mcp" / "mcp03" / "index.html").read_text(encoding="utf-8"))
    reason = before.css_first("#bottom-navigation .g-pager__reason")
    assert (reason.text(), [element.tag for element in reason.iter()]) == (summary, [])
    page = LexborHTMLParser((tmp_path / "site" / "mcp" / "mcp04" / "index.html").read_text(encoding="utf-8"))
    metas = page.head.css('meta[name="description"], meta[property="og:description"], meta[name="twitter:description"]')
    assert [meta.attributes["content"] for meta in metas] == [summary] * 3


def test_unknown_id_fails_the_strict_build_naming_page_and_id(tmp_path):
    result = build(tmp_path, {"mcp/mcp03.md": "# MCP03\n\n[[cap:no-such-capability]]\n"})

    assert result.returncode != 0
    assert "mcp/mcp03.md" in result.stderr
    assert "no-such-capability" in result.stderr


def test_specification_bar_reads_the_owasp_edition_from_risks_yml(tmp_path):
    data = copy.deepcopy(DATA)
    data["risks"]["edition"] = "2031"
    for risk in data["risks"]["risks"]:
        risk["owasp_id"] = f"{risk['id']}:2031"

    result = build(tmp_path, {}, data=data)

    assert result.returncode == 0, result.stderr
    page = LexborHTMLParser((tmp_path / "site" / "index.html").read_text(encoding="utf-8"))
    assert "OWASP MCP Top 10, 2031 edition" in " ".join(page.css_first(".g-specbar").text().split())


def test_search_index_leaves_out_excluded_pages_and_elements(tmp_path):
    hidden = "---\nsummary: Hidden.\nsearch:\n  exclude: true\n---\n\n# Hidden\n\nQuokka lives only here.\n"
    risk = (
        "---\nrisk: MCP03\n---\n\n# MCP03: Tool Poisoning\n\n## Mitigations\n\nWombat stays.\n\n"
        "<p data-search-exclude>Platypus <span>leaves</span>.</p>\n\nNumbat stays too.\n"
    )

    result = build(tmp_path, {"hidden.md": hidden, "mcp/mcp03.md": risk})

    assert result.returncode == 0, result.stderr
    docs = json.loads((tmp_path / "site" / "search" / "search_index.json").read_text(encoding="utf-8"))["docs"]
    assert not [doc["location"] for doc in docs if doc["location"].startswith("hidden/")]
    section = next(doc for doc in docs if doc["location"] == "mcp/mcp03/#mitigations")
    assert "Wombat stays." in section["text"] and "Numbat stays too." in section["text"]
    assert not [doc["location"] for doc in docs if "Quokka" in doc["text"] or "Platypus" in doc["text"]]


def test_search_index_reads_each_hover_card_in_parentheses_after_its_trigger(tmp_path):
    config = CONFIG.replace(
        "markdown_extensions:\n",
        "markdown_extensions:\n  - abbr\n  - shadcn.extensions.hover_card\n"
        "  - pymdownx.snippets:\n      base_path: [docs]\n      auto_append:\n        - includes/abbreviations.md\n",
    )
    cards = (
        "# Cards\n\nSign in with PKCE. Keep an [opaque state handle]^[A value that only the server reads.]. "
        "Its status is [[status:apim-mcp]].\n"
    )
    pages = {"cards.md": cards, "includes/abbreviations.md": "*[PKCE]: Proof Key for Code Exchange\n"}

    result = build(tmp_path, pages, config=config + "exclude_docs: |\n  /includes/\n")

    assert result.returncode == 0, result.stderr
    docs = json.loads((tmp_path / "site" / "search" / "search_index.json").read_text(encoding="utf-8"))["docs"]
    text = next(doc["text"] for doc in docs if doc["location"] == "cards/")
    assert "Sign in with PKCE (Proof Key for Code Exchange)." in text, text
    assert "Keep an opaque state handle (A value that only the server reads.)." in text, text
    assert "Its status is Preview (Checked 2026-11-26)." in text, text


def test_search_weights_titles_whole_pages_and_front_matter_boost(tmp_path):
    boosted = "---\nsummary: Boosted.\nsearch:\n  boost: 1.5\n---\n\n# Boosted\n\n## Part\n\nText.\n"

    result = build(tmp_path, {"boosted.md": boosted})

    assert result.returncode == 0, result.stderr
    search = tmp_path / "site" / "search"
    docs = {doc["location"]: doc for doc in json.loads((search / "search_index.json").read_text(encoding="utf-8"))["docs"]}
    assert (docs["boosted/"]["boost"], docs["boosted/#boosted"]["boost"], docs["boosted/#part"]["boost"]) == (3, 1.5, 1.5)
    assert docs["mcp/mcp03/"]["boost"] == 2
    assert "boost" not in docs["mcp/mcp03/#mcp03-tool-poisoning"]
    worker = (search / "worker.js").read_text(encoding="utf-8")
    assert "this.field('title', {boost: 10});" in worker
    assert "this.add(doc, {boost: doc.boost || 1});" in worker


def test_check_links_fails_a_relative_link_that_climbs_out_of_the_site(tmp_path):
    result = check_links(tmp_path, {"index.md": "# Home\n\nSee [Sherpa](../sherpa/).\n"})

    assert result.returncode == 1
    outside = f"https://microsoft.github.io/sherpa/ is outside {SITE_URL}"
    assert result.stdout.splitlines()[:-1] == [f"  index.html: ../sherpa/ ({outside})"]


def test_check_links_reports_a_link_with_an_empty_path_segment(tmp_path):
    result = check_links(tmp_path, {"index.md": "# Home\n\n<a href=\"/mcp-azure-security-guide//\">Home</a>\n"})

    assert result.returncode == 1
    empty = f"{SITE_URL}/ has an empty path segment after /mcp-azure-security-guide/"
    assert result.stdout.splitlines()[:-1] == [f"  index.html: /mcp-azure-security-guide// ({empty})"]


def test_check_links_fails_a_moved_anchor_whose_target_id_is_missing(tmp_path):
    data = copy.deepcopy(DATA)
    data["moved_anchors"] = {"index.md#owasp-mcp-top-10": "mcp/index.md#no-such-section"}

    result = check_links(tmp_path, {}, data=data)

    assert result.returncode == 1
    missing = "no id 'no-such-section' in mcp/index.html"
    assert result.stdout.splitlines()[:-1] == [
        f"  index.html: moved anchor #owasp-mcp-top-10 points to mcp/#no-such-section ({missing})"
    ]

def test_the_static_suite_build_fails_on_a_warning(tmp_path):
    build(tmp_path, {})
    (tmp_path / "docs" / "index.md").write_text("# Home\n\nSee [a missing page](missing.md).\n", encoding="utf-8")
    sys.path.insert(0, str(ROOT / "tools" / "verify"))
    import run_all

    command = [part.replace(run_all.SITE, str(tmp_path / "strict-site")) for part in run_all.BUILD.command]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode != 0
    assert "missing.md" in result.stderr
