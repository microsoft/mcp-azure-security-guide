"""Check that every fenced code block in the Markdown sources parses in the language its fence names.

Blocks inside admonitions and content tabs count too. Each language tag has its own check:

- python, py: ast.parse, then compile. Top-level await is allowed, as in the asyncio REPL.
- json: json.loads. jsonc: json.loads after removing // comments.
- yaml, yml: yaml.safe_load_all.
- xml: well-formed once the API Management policy expressions, @(...) and @{...}, are blanked out. A
  fragment with several top-level elements, such as <inbound> and <outbound>, is wrapped in one root.
- bicep: `bicep build`, or `az bicep build` when bicep is not on PATH. Errors fail and warnings are notes.
- kusto, kql: syntax diagnostics from Microsoft's Kusto language service. Table and column names are not
  resolved, because there is no schema. Run `npm ci` in tools/verify/kusto first.

Blocks in other languages are skipped and counted. A block whose first line is a comment containing
"snippet: skip" is skipped and listed. When a check's tool is missing, its blocks are skipped with the reason.

Usage: python tools/verify/check_snippets.py [--docs DOCS_DIR]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
from collections import Counter, defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree
from xml.parsers import expat

import yaml

import sitecheck

KUSTO = Path(__file__).with_name("kusto")
FENCE = re.compile(r"(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})[ \t]*(?P<info>.*)")
# The first word of the info string, or the first class of an attribute list such as { .python title="x" }.
LANGUAGE = re.compile(r"\{[^}]*?\.([\w#+-]+)|\.?([\w#.+-]+)")
ALIASES = {"py": "python", "yml": "yaml", "kql": "kusto"}
OPT_OUT = "snippet: skip"
COMMENT_STARTS = ("#", "//", "/*", "<!--", "--", ";")
JSONC_COMMENT = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*')
XML_DECLARATION = re.compile(r"\A\s*<\?xml\b.*?\?>", re.S)
POLICY_EXPRESSION = re.compile(r"@[({]")
# Brackets inside a C# string, char, or comment do not count toward the end of a policy expression.
CSHARP_TOKEN = re.compile(
    r"(?P<open>[({\[])|(?P<close>[)}\]])"
    r"|//[^\n]*|/\*.*?\*/"
    r'|(?:@\$?|\$@)"(?:[^"]|"")*"'
    r'|\$?"(?:\\.|[^"\\\n])*"'
    r"|'(?:\\.|[^'\\\n])*'",
    re.S,
)
BICEP_DIAGNOSTIC = re.compile(r"\((?P<line>\d+),\d+\) : (?P<level>Error|Warning|Info) (?P<message>.+?)(?: \[\S+\])?$")
# Each build starts the .NET Bicep compiler, and az adds a Python process, so cap the parallel builds.
BICEP_WORKERS = 4


@dataclass(frozen=True)
class Block:
    page: Path
    line: int  # Line of the opening fence. Line n of the code is line `line + n` of the page.
    lang: str
    code: str
    closed: bool


@dataclass(frozen=True)
class Finding:
    line: int | None  # Line within the block's code, when the parser reports one.
    message: str
    error: bool = True


class Unavailable(Exception):
    """The tool for a check is not installed, so the blocks it would check are skipped for this reason."""


def extract(page: Path) -> list[Block]:
    """Every fenced code block in a Markdown file, with the indentation of its fence removed from its code.

    As in pymdownx.superfences, a fence closes on the same run of backticks or tildes at the same
    indentation, and a less indented line before that leaves it unclosed.
    """
    lines = page.read_text(encoding="utf-8").split("\n")
    blocks, index = [], 0
    while index < len(lines):
        opener = FENCE.fullmatch(lines[index])
        index += 1
        if opener is None or (opener["fence"].startswith("`") and "`" in opener["info"]):
            continue
        start, indent, fence, code, closed = index, opener["indent"], opener["fence"], [], False
        while index < len(lines) and not closed:
            line = lines[index]
            if line.strip() and not line.startswith(indent):
                break
            index += 1
            content = line[len(indent) :] if line.strip() else ""
            closed = content.rstrip() == fence
            if not closed:
                code.append(content)
        tag = LANGUAGE.match(opener["info"])
        lang = (tag[1] or tag[2]).lower() if tag else ""
        blocks.append(Block(page, start, ALIASES.get(lang, lang), "\n".join(code), closed))
    return blocks


def opted_out(code: str) -> bool:
    first = code.split("\n", 1)[0].strip()
    return first.startswith(COMMENT_STARTS) and OPT_OUT in first


def check_python(code: str) -> list[Finding]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            compile(ast.parse(code), "<snippet>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        except SyntaxError as error:
            return [Finding(error.lineno, error.msg)]
    return [Finding(warning.lineno, str(warning.message), error=False) for warning in caught]


def check_json(code: str) -> list[Finding]:
    try:
        json.loads(code)
    except json.JSONDecodeError as error:
        return [Finding(error.lineno, error.msg)]
    return []


def check_jsonc(code: str) -> list[Finding]:
    return check_json(JSONC_COMMENT.sub(lambda match: match[1] or "", code))


def check_yaml(code: str) -> list[Finding]:
    try:
        list(yaml.safe_load_all(code))
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        return [Finding(mark.line + 1 if mark else None, getattr(error, "problem", None) or str(error))]
    return []


def check_xml(code: str) -> list[Finding]:
    text, position = code, 0
    while expression := POLICY_EXPRESSION.search(text, position):
        position = expression_end(text, expression.end() - 1)
        if position is None:
            line = text.count("\n", 0, expression.start()) + 1
            return [Finding(line, f"the policy expression {expression[0]} is never closed")]
        text = text[: expression.start()] + blank(text[expression.start() : position]) + text[position:]
    text = XML_DECLARATION.sub(lambda match: blank(match[0]), text)
    try:
        ElementTree.fromstring(f"<snippet>{text}</snippet>")
    except ElementTree.ParseError as error:
        return [Finding(error.position[0], expat.ErrorString(error.code))]
    return []


def expression_end(text: str, start: int) -> int | None:
    """Index just past the bracket that closes the one at text[start], or None when it never closes."""
    depth = 0
    for token in CSHARP_TOKEN.finditer(text, start):
        depth += (token.lastgroup == "open") - (token.lastgroup == "close")
        if depth == 0:
            return token.end()
    return None


def blank(text: str) -> str:
    """Spaces in place of every character but line breaks, so line numbers stay the same."""
    return re.sub(r"[^\n]", " ", text)


def check_bicep(codes: list[str]) -> list[list[Finding]]:
    if bicep := shutil.which("bicep"):
        command = [bicep, "build", "--stdout"]
    elif az := shutil.which("az"):
        command = [az, "bicep", "build", "--stdout", "--file"]
    else:
        raise Unavailable("neither az nor bicep is on PATH")
    scratch = sitecheck.REPO / ".scratch"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="snippets-", dir=scratch) as temp:
        files = [Path(temp) / f"block{number}.bicep" for number in range(len(codes))]
        for file, code in zip(files, codes):
            file.write_text(code, encoding="utf-8")
        with ThreadPoolExecutor(BICEP_WORKERS) as pool:
            return list(pool.map(lambda file: build_bicep(command, file), files))


def build_bicep(command: list[str], file: Path) -> list[Finding]:
    run = subprocess.run(
        [*command, str(file)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    diagnostics = filter(None, map(BICEP_DIAGNOSTIC.search, run.stderr.splitlines()))
    findings = [Finding(int(match["line"]), match["message"], match["level"] == "Error") for match in diagnostics]
    if run.returncode and not any(finding.error for finding in findings):
        findings.append(Finding(None, f"bicep build failed: {run.stderr.strip()}"))
    return findings


def check_kusto(codes: list[str]) -> list[list[Finding]]:
    node = shutil.which("node")
    if node is None:
        raise Unavailable("node is not on PATH")
    if not (KUSTO / "node_modules" / "@kusto" / "language-service-next").is_dir():
        raise Unavailable("the Kusto language service is not installed; run npm ci in tools/verify/kusto")
    run = subprocess.run(
        [node, str(KUSTO / "parse.mjs")],
        input=json.dumps(codes),
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return [
        [Finding(diagnostic["line"], diagnostic["message"], diagnostic["severity"] == "Error") for diagnostic in query]
        for query in json.loads(run.stdout)
    ]


def each(check: Callable[[str], list[Finding]]) -> Callable[[list[str]], list[list[Finding]]]:
    return lambda codes: [check(code) for code in codes]


# Each check takes the code of every block in its language and returns the findings for each block.
CHECKS: dict[str, Callable[[list[str]], list[list[Finding]]]] = {
    "python": each(check_python),
    "json": each(check_json),
    "jsonc": each(check_jsonc),
    "yaml": each(check_yaml),
    "xml": each(check_xml),
    "bicep": check_bicep,
    "kusto": check_kusto,
}


def shown(page: Path) -> str:
    page = page.resolve()
    return page.relative_to(sitecheck.REPO).as_posix() if page.is_relative_to(sitecheck.REPO) else page.as_posix()


def tally(counts: Counter[str]) -> str:
    return ", ".join(f"{name} {count}" for name, count in sorted(counts.items())) or "none"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that every fenced code block parses in its language.")
    parser.add_argument("--docs", type=Path, default=sitecheck.DOCS, help="directory of Markdown files")
    args = parser.parse_args()
    if not args.docs.is_dir():
        parser.error(f"{args.docs} is not a directory")

    report: list[tuple[Block, str, int | None, str]] = []
    checked, skipped = Counter(), Counter()
    queues: dict[str, list[Block]] = defaultdict(list)
    for block in (block for page in sorted(args.docs.rglob("*.md")) for block in extract(page)):
        if not block.closed:
            checked[block.lang] += 1
            report.append((block, "FAIL", None, "the fence is never closed"))
        elif opted_out(block.code):
            skipped[OPT_OUT] += 1
            report.append((block, "skip", None, OPT_OUT))
        elif block.lang in CHECKS:
            queues[block.lang].append(block)
        else:
            skipped[block.lang or "untagged"] += 1

    for lang, queue in queues.items():
        try:
            results = CHECKS[lang]([block.code for block in queue])
        except Unavailable as reason:
            skipped[lang] += len(queue)
            report.extend((block, "skip", None, str(reason)) for block in queue)
            continue
        checked[lang] += len(queue)
        for block, findings in zip(queue, results):
            for finding in findings:
                line = block.line + finding.line if finding.line else None
                report.append((block, "FAIL" if finding.error else "note", line, finding.message))

    for block, kind, line, message in sorted(report, key=lambda entry: (entry[0].page, entry[0].line)):
        at = f" (line {line})" if line else ""
        print(f"  {kind} {shown(block.page)}:{block.line} {block.lang}{at}: {message}")
    failures = len({block for block, kind, _, _ in report if kind == "FAIL"})
    print(f"Checked {checked.total()} code blocks: {tally(checked)}")
    print(f"Skipped {skipped.total()} code blocks: {tally(skipped)}")
    print(f"{'FAIL' if failures else 'PASS'}: {failures} of {checked.total()} checked code blocks fail")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
