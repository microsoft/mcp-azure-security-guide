"""The hook inside a real MkDocs build: links, banner, meta description, front matter icons, and images."""

from __future__ import annotations

import subprocess
import sys

import yaml
from PIL import Image
from selectolax.lexbor import LexborHTMLParser

from conftest import DATA, PAGES, ROOT

CONFIG = f"""
site_name: Hook test
theme:
  name: material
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
      alternate_style: true
      slugify: !!python/object/apply:pymdownx.slugs.slugify
        kwds:
          case: lower
"""


def build(tmp_path, pages: dict[str, str]) -> subprocess.CompletedProcess:
    docs = tmp_path / "docs"
    for path, text in {**PAGES, **pages}.items():
        (docs / path).parent.mkdir(parents=True, exist_ok=True)
        (docs / path).write_text(text, encoding="utf-8")
    (docs / "data").mkdir()
    for name, content in DATA.items():
        (docs / "data" / f"{name}.yml").write_text(yaml.safe_dump(content), encoding="utf-8")
    Image.new("RGB", (64, 48)).save(docs / "photo.png")
    (tmp_path / "mkdocs.yml").write_text(CONFIG, encoding="utf-8")
    command = [sys.executable, "-m", "mkdocs", "build", "--strict", "-q", "-f", str(tmp_path / "mkdocs.yml")]
    return subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")


def test_risk_page_builds_with_relative_links_banner_and_description(tmp_path):
    risk = "---\nrisk: MCP03\n---\n\n# MCP03: Tool Poisoning\n\nSee [[risk:MCP04]] and [[cap:apim-mcp]].\n"
    home = "---\nsummary: The guide home.\nicon: shield-key\n---\n\n# Home\n\n![A photo](photo.png)\n"

    result = build(tmp_path, {"mcp/mcp03.md": risk, "index.md": home})

    assert result.returncode == 0, result.stderr
    page = LexborHTMLParser((tmp_path / "site" / "mcp" / "mcp03" / "index.html").read_text(encoding="utf-8"))
    banner = page.css_first("article header.g-banner.g-banner--risk")
    assert banner.css_first("h1").attributes["id"] == "mcp03-tool-poisoning"
    assert " ".join(banner.css_first(".g-banner__eyebrow").text().split()) == "Risks"
    assert page.css_first("article a.g-chip--risk").attributes["href"] == "../mcp04/"
    summary = DATA["risks"]["risks"][0]["summary"]
    assert page.css_first('meta[name="description"]').attributes["content"] == summary
    home_page = LexborHTMLParser((tmp_path / "site" / "index.html").read_text(encoding="utf-8"))
    img = home_page.css_first("article img")
    assert (img.attributes["width"], img.attributes["height"], img.attributes["loading"]) == ("64", "48", "lazy")
    assert home_page.css_first("article .g-banner__icon svg") is not None


def test_unknown_id_fails_the_strict_build_naming_page_and_id(tmp_path):
    result = build(tmp_path, {"mcp/mcp03.md": "# MCP03\n\n[[cap:no-such-capability]]\n"})

    assert result.returncode != 0
    assert "mcp/mcp03.md" in result.stderr
    assert "no-such-capability" in result.stderr
