from __future__ import annotations

import subprocess
import sys

import yaml

from conftest import DATA, PAGES, ROOT

CHECK = ROOT / "tools" / "verify" / "check_conformance.py"
SECTIONS = {
    "Key takeaways": "- Pin versions.",
    "Real-world scenario": '!!! attack "Scenario"\n\n    A story.\n\n    <!-- guide:seen-in-production -->',
    "Understanding the risk": "Prose.\n\n```python\n## not a heading\n```",
    "The Azure solution": "| Control | Service |\n|---|---|\n| Gateway | [[svc:apim]] |",
    "Implement": '=== "Bicep"\n\n    ```bicep\n    resource x\n    ```',
    "Detect and respond": "Query the logs.",
    "Review checklist": "- [ ] Pinned.",
    "Try it hands-on": "<!-- guide:hands-on -->",
    "Next steps": "<!-- guide:next-steps -->",
}


def risk_page(sections: dict[str, str], front_matter: str = "risk: MCP03") -> str:
    body = "\n\n".join(f"## {title}\n\n{content}" for title, content in sections.items())
    return f"---\n{front_matter}\n---\n\n# MCP03: Tool Poisoning\n\n{body}\n"


def run(tmp_path, pages: dict[str, str]) -> subprocess.CompletedProcess:
    docs = tmp_path / "docs"
    for path, text in {**PAGES, **pages}.items():
        (docs / path).parent.mkdir(parents=True, exist_ok=True)
        (docs / path).write_text(text, encoding="utf-8")
    (docs / "data").mkdir()
    for name, content in DATA.items():
        (docs / "data" / f"{name}.yml").write_text(yaml.safe_dump(content), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(CHECK), "--docs", str(docs)], capture_output=True, text=True, encoding="utf-8"
    )


def test_conforming_risk_page_passes(tmp_path):
    result = run(tmp_path, {"mcp/mcp03.md": risk_page(SECTIONS)})

    assert result.returncode == 0, result.stdout
    assert result.stdout.startswith("PASS: 1 risk pages")


def test_sections_out_of_order_empty_sections_and_stubs_fail(tmp_path):
    reordered = dict(reversed(list(SECTIONS.items())))
    emptied = {**SECTIONS, "Implement": "<!-- guide:stub -->\n<!-- a writer's note -->"}
    pages = {
        "mcp/mcp03.md": risk_page(reordered),
        "mcp/mcp04.md": risk_page(emptied, front_matter="risk: MCP04\nsummary: Repeats risks.yml."),
        "adoption/deploy.md": "# Deploy\n\n<!-- guide:stub -->\n\n`<!-- guide:stub -->` in code is fine.\n",
    }

    result = run(tmp_path, pages)

    assert result.returncode == 1
    report = result.stdout.splitlines()
    stub_line = pages["mcp/mcp04.md"].splitlines().index("<!-- guide:stub -->") + 1
    assert any(line.startswith("  mcp/mcp03.md: H2 sections are ['Next steps'") for line in report)
    assert "  mcp/mcp04.md: section 'Implement' is empty" in report
    assert f"  mcp/mcp04.md:{stub_line}: <!-- guide:stub --> is still in place" in report
    assert "  adoption/deploy.md:3: <!-- guide:stub --> is still in place" in report
    assert any("mcp/mcp04.md: front matter: summary: not allowed on a risk page" in line for line in report)
    assert report[-1].startswith("FAIL: 2 risk pages")


def test_section_holding_only_a_multi_line_comment_is_empty(tmp_path):
    commented = {**SECTIONS, "Implement": "<!-- TODO: write this section\n`az deployment` steps go here\n-->"}

    result = run(tmp_path, {"mcp/mcp03.md": risk_page(commented)})

    assert result.returncode == 1
    assert "  mcp/mcp03.md: section 'Implement' is empty" in result.stdout.splitlines()
