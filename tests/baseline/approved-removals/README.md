# Approved sentence removals

`tools/verify/check_parity.py` fails when a sentence from `tests/baseline/sentences.jsonl` is missing from every page of a new build. To approve a removal, add an entry to the YAML file for the baseline page that lost the sentence.

Each baseline page has its own file, so writers working on different pages do not edit the same file. The file name is the page key. Form it by stripping the outer slashes from the page path and replacing each inner `/` with `__`. The home page `/` uses `index`.

These examples map baseline pages to file names:

| Page | File |
|---|---|
| `/` | `index.yml` |
| `/mcp/mcp03-tool-poisoning/` | `mcp__mcp03-tool-poisoning.yml` |
| `/adoption/enterprise-patterns/` | `adoption__enterprise-patterns.yml` |

Each file holds a YAML list of entries with three required keys:

```yaml
- page: /mcp/mcp03-tool-poisoning/
  sentence: "Key Takeaways:"
  reason: Promoted to a "Key Takeaways" heading in UX32.
```

Set each key as follows:

- `page` is the baseline page path and must match the file name.
- `sentence` is the text that `check_parity.py` prints. Matching ignores differences in whitespace, quotes, dashes, and ellipses.
- `reason` explains why the sentence is gone for the pull request reviewer.

To check one page, build the site and pass the page path or page key to `--page`:

```
python -m properdocs build --strict -d .scratch/site
python tools/verify/check_parity.py .scratch/site --page /mcp/mcp03-tool-poisoning/
```
