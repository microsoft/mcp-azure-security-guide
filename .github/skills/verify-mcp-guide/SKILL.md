---
name: verify-mcp-guide
description: Drive the MCP Azure Security Guide, the MkDocs Material site published at microsoft.github.io/mcp-azure-security-guide, the way a reader does and keep the proof. It builds the site strictly, serves it under its production base path, checks the instance, runs Chromium journeys for search, risk pages, the Azure services catalog, navigation, cookie consent and feedback, and Copy page and print, and saves screenshots and ARIA snapshots. Use it after changing docs, data files, hooks, templates, CSS, or guide.js, before claiming a site change works, or when asked to verify or demo the guide.
---

# Verify the MCP Azure Security Guide

Readers use the static site that `mkdocs build` writes. This skill builds it from your checkout, serves it the way GitHub Pages does, drives it in Chromium, and saves evidence that survives cleanup. It reuses the repository's own tools: `tests/e2e/siteserver.py` serves the build, `tests/e2e/conftest.py` opens isolated tabs, and `tests/e2e/sitefacts.py` reads the expected values from `mkdocs.yml` and `docs/data/`.

Two other checks cover what a browser cannot see. Run them as well when your change touches their area:

- `python tools/verify/run_all.py` runs the strict build, anchors, links, parity, images, conformance, snippets, hook tests, and diagram tests.
- `python -m pytest tests/e2e --site <site>` runs the full browser suite: accessibility, page weight, layout budgets, print, consent, redirects, and search. Visual baselines run only in `python tests/e2e/container.py`.

## Set up once

- Use the Python that has `requirements-docs.txt` and `tools/verify/requirements.txt` installed. In this checkout that is `.venv\Scripts\python.exe` on Windows or `.venv/bin/python` elsewhere. A worktree under `.scratch/wt/<name>/` has no venv, so use `..\..\..\.venv\Scripts\python.exe` from its root.
- Install Chromium for the pinned Playwright: `python -m playwright install chromium`.
- Run every command from the repository root. In this file, `python` means that interpreter and `verify.py` means `.github/skills/verify-mcp-guide/scripts/verify.py`.
- `verify.py` sets `PYTHONIOENCODING=utf-8` and `NO_MKDOCS_2_WARNING=1` for the build. You do not need to set them.

## Launch

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py launch
```

Launch does four things:

1. It runs `python -m mkdocs build --strict` into `test-results/verify-instances/<run>/site`. This takes about 15 seconds. The run id is a timestamp such as `20261127-024015`.
2. It starts `tests/e2e/siteserver.py` detached, on a free port, so the server outlives your shell.
3. It waits for the server's `ready on http://127.0.0.1:<port>/mcp-azure-security-guide/` line.
4. It runs the doctor.

The instance is ready when launch exits 0 and prints `Run <run> serves <url>`. Pass `--port 8700` to pin the port, for example to open the URL in another browser.

If the strict build fails, launch exits 1, prints the end of the log, and keeps the whole log at `test-results/verify/<run>/build.log`. CI runs the same strict build, so fix the build before you verify anything.

Each launch is a new run with its own build, port, and folders, so several instances can run side by side. The other commands take `--run <run>`. Without it they use the only instance, and they refuse to choose when several instances exist. Always pass `--run` when another agent may be verifying in the same checkout.

## Doctor

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py doctor --run <run>
```

The doctor is read-only. Run it first whenever anything looks wrong. It prints one line per check and exits 1 when any check fails.

| Check | It passes when | When it fails |
|---|---|---|
| `server process` | the PID in `instance.json` runs `siteserver.py` for this run's site | Run cleanup, then launch. |
| `serves this build` | the URL answers 200 with this run's `index.html`, byte for byte | Another program owns the port. Run cleanup, then launch. |
| `build is current` | `HEAD`, uncommitted changes, and untracked files under `docs`, `overrides`, `hooks`, `schema`, `mkdocs.yml`, and `requirements-docs.txt` hash to the launch value | You edited the site after launch. Run cleanup, then launch. |
| `Chromium` | Playwright launches Chromium | Run `python -m playwright install chromium`. |

`drive` and `snap` run the doctor themselves, append it to `doctor.log` in the evidence folder, and exit 2 without driving when a check fails.

## Drive

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py drive risk-page --run <run>
python .github/skills/verify-mcp-guide/scripts/verify.py drive all --run <run>
```

Each feature has a journey in `scripts/journeys.py` and a recipe in `features/`. Read [the feature map](features/README.md) before you drive. Drive every feature your change can reach, not only the convenient one.

| Feature | It proves | Recipe |
|---|---|---|
| `search` | `/` opens search; risk ids, titles, and service names find the right page; no match; shared `?q=` links; phone entry | [search.md](features/search.md) |
| `risk-page` | the MCP03 banner, wide and narrow diagrams, text description, full-size SVG, capability note popover, and related risks | [risk-page.md](features/risk-page.md) |
| `azure-services` | the catalog link, one section per service, `#key-vault` deep link, service details, and covering risks | [azure-services.md](features/azure-services.md) |
| `navigation` | header tabs, two taps on a phone, old URL redirects, moved anchors, and the specification bar | [navigation.md](features/navigation.md) |
| `consent-and-feedback` | no Google request before consent, Google Analytics after Accept, the feedback vote, and Manage cookies | [consent-and-feedback.md](features/consent-and-feedback.md) |
| `copy-and-print` | Copy page as Markdown, printing a risk page, and the printable baseline checklist | [copy-and-print.md](features/copy-and-print.md) |

A journey opens every page in a fresh browser context through `conftest.new_tab`. That context blocks every host except the local server and records each blocked request. Steps act the way a reader does: they click, type key by key, press keys, and open URLs. Each step checks the page against the data files and stops the journey at the first mismatch. `drive` exits 0 when every step passes and 1 when a step fails.

For a page that no journey covers, take a snapshot:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py snap /mcp/azure-services/ --width 390 --scheme dark --full-page --run <run>
```

To verify a new behavior, add a function to `FEATURES` in `scripts/journeys.py`. Use `journey.open(path, width=..., stubs=...)` and one `journey.step(name, page, want=..., saw=..., ok=..., region=...)` per observable result. Add or update the feature file in the same change, and drive the journey until it passes. When the behavior changes on purpose, update the journey and its feature file together.

Prefer these handles over positions. They come from `overrides/`, `hooks/guide_lib/`, and `docs/javascripts/guide.js`:

- The search box is the textbox named `Search`. Results are `.md-search-result__link`, and the count line is `.md-search-result__meta`.
- The navigation landmarks are named `Tabs`, `Navigation`, and `Related pages`. The phone menu button is `header label[for='__drawer']`.
- A risk banner is `header.g-banner--risk`. A diagram is `figure#diagram-<name>` with `.g-diagram__art--wide` and `.g-diagram__art--narrow`.
- A capability note opens from `button.g-cap__info`, named `Note on <capability>`, into a `span.g-cap__note[popover]`.
- The page buttons are named `Copy page as Markdown`, `Manage cookies`, `Yes`, and `No`. The feedback form is `form.g-feedback`.

## Evidence

Evidence for a run goes to `test-results/verify/<run>/`. The `test-results/` line in `.gitignore` keeps it out of git.

- `run.json` records the run id, URL, PID, site folder, `HEAD`, and source hash at launch.
- `build.log` is the strict build output.
- `doctor.log` gets one entry each time `drive` or `snap` checks the instance.
- `<feature>/journey.md` pairs each step's expected and observed result and lists the blocked requests to other hosts. A second drive of the same feature in one run writes `<feature>-2/`.
- `<feature>/NN-<step>.png` is the viewport after the step. `NN-<step>.aria.yml` is the ARIA snapshot of the step's region.
- `copy-and-print/` also holds `copied-page.md`, `risk-page.pdf`, and `baseline.pdf`. `snaps/` holds `snap` output.

Hold every proof to these standards:

- Drive the real reader path. Do not set page state through scripts. Two exceptions sit at the boundary with Microsoft's WCP consent script: `test_consent.STUBS` stands in for that script, and the consent journey counts calls to the stub's `manageConsent`.
- Capture the action and the state it produced. A final screenshot alone is not proof.
- Check side effects next to the visible state: the gtag request and the `feedback` event in `window.dataLayer`, the clipboard text, the PDFs, the redirect target, and the SVG response.
- Keep Google blocked. The analytics property in `mkdocs.yml` is production's, so an unblocked run would send test hits to it.
- Report a failing step as a failure, with its `journey.md` row. Never weaken a journey to make it pass. A known product bug keeps its step failing and is listed under the feature's Gotchas.

## Cleanup

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py cleanup --run <run>
```

Cleanup works only from the PID in `instance.json` and never by process name. It reads the command line of that PID and stops the process only when it is `siteserver.py` for this run's site. It waits for the process to exit, checks that the URL no longer answers, and deletes `test-results/verify-instances/<run>/`. If the process does not exit within 15 seconds, cleanup keeps that folder and exits 1. Stop that PID yourself, then rerun cleanup.

Cleanup never touches `test-results/verify/`. It prints `Evidence kept: test-results/verify/<run> (<n> files)`, so read that line to confirm the proof survived.

Cleanup is safe to repeat. Run it after every failed iteration too. With nothing left, it prints `No instance to clean up.` and exits 0. `cleanup --all` cleans every instance in this checkout, including one that another agent launched, and folders left by a crashed launch.

## Helpers

- `scripts/verify.py` runs `launch`, `doctor`, `drive`, `snap`, and `cleanup`. Run `verify.py <command> --help` for every option.
- `scripts/journeys.py` holds the `Journey` recorder and one function per feature.
- The scripts import modules from `tests/e2e/`: `siteserver`, `sitefacts`, `conftest.new_tab`, `test_consent` for `STUBS` and `GOOGLE`, `test_print` for `CHROME`, and `test_layout` for `click_failure_reason`. If you rename any of them, update the scripts in the same change.
