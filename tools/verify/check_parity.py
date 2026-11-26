"""Check that no baseline sentence disappeared from a built site unless a reviewer approved its removal.

A sentence counts as present when it appears on any page of the new build, so moved text passes.
Matching ignores differences in whitespace, quotes, dashes, and ellipses. Any other change, such as a
changed word, counts as a removal. Approved removals live in tests/baseline/approved-removals/<page-key>.yml.
The README.md in that directory shows the format.

Usage: python tools/verify/check_parity.py SITE_DIR [--page /mcp/mcp03-tool-poisoning/]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

import sitecheck

APPROVAL_KEYS = ("page", "sentence", "reason")


def match_key(sentence: str) -> str:
    """The sentence with all whitespace removed and dash runs collapsed, for comparison only."""
    return re.sub(r"-+", "-", "".join(sitecheck.normalize(sentence).split()))


def load_approved(directory: Path) -> set[tuple[str, str]]:
    """(page key, match key) of every approved removal, after checking that each entry is well formed."""
    approved = set()
    for file in sorted(directory.glob("*.yml")):
        entries = yaml.safe_load(file.read_text(encoding="utf-8")) or []
        if not isinstance(entries, list):
            sys.exit(f"{file}: expected a list of {{page, sentence, reason}} entries")
        for entry in entries:
            valid = isinstance(entry, dict) and all(
                isinstance(entry.get(key), str) and entry[key].strip() for key in APPROVAL_KEYS
            )
            if not valid:
                sys.exit(f"{file}: every entry needs a page, a sentence, and a reason: {entry!r}")
            if sitecheck.page_key(entry["page"]) != file.stem:
                sys.exit(f"{file}: the entry for {entry['page']} belongs in {sitecheck.page_key(entry['page'])}.yml")
            approved.add((file.stem, match_key(entry["sentence"])))
    return approved


def main() -> int:
    parser = argparse.ArgumentParser(description="Report baseline sentences missing from a built site.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--page", help="report one baseline page only, as a URL path or a page key")
    parser.add_argument("--baseline", type=Path, default=sitecheck.BASELINE / "sentences.jsonl")
    parser.add_argument("--approved", type=Path, default=sitecheck.BASELINE / "approved-removals")
    args = parser.parse_args()

    baseline = [json.loads(line) for line in args.baseline.read_text(encoding="utf-8").splitlines() if line]
    if args.page:
        wanted = sitecheck.page_key(args.page)
        baseline = [record for record in baseline if sitecheck.page_key(record["page"]) == wanted]
        if not baseline:
            parser.error(f"no baseline sentences for page key {wanted!r}")
    present = {match_key(s) for html in sitecheck.pages(args.site).values() for s in sitecheck.sentences(html)}
    approved = load_approved(args.approved) if args.approved.is_dir() else set()

    missing = defaultdict(list)
    approved_count = 0
    for record in baseline:
        sentence_key = match_key(record["sentence"])
        if sentence_key in present:
            continue
        if (sitecheck.page_key(record["page"]), sentence_key) in approved:
            approved_count += 1
        else:
            missing[record["page"]].append(record["sentence"])

    for page, sentences in missing.items():
        print(f"{page}: {len(sentences)} missing, approve in {args.approved.name}/{sitecheck.page_key(page)}.yml")
        for sentence in sentences:
            print(f"  - {json.dumps(sentence, ensure_ascii=False)}")
    scope = f"page {baseline[0]['page']}" if args.page else f"{len({record['page'] for record in baseline})} pages"
    count = sum(len(sentences) for sentences in missing.values())
    print(
        f"{'FAIL' if missing else 'PASS'}: {len(baseline)} baseline sentences on {scope}, "
        f"{count} missing without approval, {approved_count} approved removals"
    )
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
