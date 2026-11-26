# Approved sentence removals

`tools/verify/check_parity.py` fails when a sentence in `tests/baseline/sentences.jsonl` appears on no page of a new build. To approve a removal, add an entry to the file for the baseline page that lost the sentence.

Each baseline page has its own file, so writers who work on different pages never edit the same file. The file name is the page key: the page path without its outer slashes, with each inner `/` replaced by `__`. The home page `/` uses `index`.

| Page | File |
|---|---|
| `/` | `index.yml` |
| `/mcp/mcp03-tool-poisoning/` | `mcp__mcp03-tool-poisoning.yml` |
| `/adoption/enterprise-patterns/` | `adoption__enterprise-patterns.yml` |

Each file holds a list of entries with three keys:

```yaml
- page: /mcp/mcp03-tool-poisoning/
  sentence: "Key Takeaways:"
  reason: Promoted to a "Key Takeaways" heading in UX32.
```

- `page` is the baseline page path. It must match the file name.
- `sentence` is the text that `check_parity.py` prints. Matching ignores differences in whitespace, quotes, dashes, and ellipses.
- `reason` says why the sentence is gone, for the reviewer of the pull request.

To check one page, build the site and pass the page path or the page key to `--page`:

```
python -m mkdocs build --strict -d .scratch/site
python tools/verify/check_parity.py .scratch/site --page /mcp/mcp03-tool-poisoning/
```
