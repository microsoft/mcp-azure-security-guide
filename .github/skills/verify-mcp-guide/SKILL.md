---
name: verify-mcp-guide
description: Build the MCP Azure Security Guide strictly, serve it under its production base path, check the instance, run Chromium journeys, and save screenshots and ARIA snapshots. Covers search, risk pages, the Azure services catalog, navigation, cookie consent and feedback, and Copy page and print for the mkdocs-shadcn site published at microsoft.github.io/mcp-azure-security-guide. Use after changing docs, data files, hooks, templates, CSS, or guide.js, before claiming a site change works, or when asked to verify or demo the guide.
---

# Verify the MCP Azure Security Guide

Readers use the static site that `properdocs build` writes. This skill builds the site from your checkout, serves it under the GitHub Pages base path, drives it in Chromium, and saves evidence that survives cleanup. Three of the seven modules it reuses from `tests/e2e/` do most of the work. `tests/e2e/siteserver.py` serves the build, `tests/e2e/conftest.py` opens isolated tabs, and `tests/e2e/sitefacts.py` reads expected values from `properdocs.yml` and `docs/data/`.

Two other commands check what a browser journey cannot see. Run them when your change touches their scope:

- `python tools/verify/run_all.py` runs the strict build, anchors, links, parity, images, conformance, snippets, contrast, hook tests, diagram tests, and diagram freshness.
- `python -m pytest tests/e2e --site <site>` runs the full browser suite for accessibility, page weight, chrome and layout, content rendering, print, consent, redirects, and search. Visual baselines run only in `python tests/e2e/container.py`.

## Set up once

Complete these setup steps before you run `verify.py`:

1. Use the Python interpreter with `requirements-docs.txt` and `tools/verify/requirements.txt` installed. In the main checkout, use `.venv\Scripts\python.exe` on Windows or `.venv/bin/python` elsewhere. A worktree under `.scratch/wt/<name>/` has no `.venv`, so use `..\..\..\.venv\Scripts\python.exe` from the worktree root.
2. Install Chromium for the pinned Playwright version with `python -m playwright install chromium`.
3. Run every command from the repository root. In this skill, `python` means that interpreter and `verify.py` means `.github/skills/verify-mcp-guide/scripts/verify.py`.

`verify.py` sets `PYTHONIOENCODING=utf-8` for the build, so you do not need to set it.

## Launch

Start a verified instance with `launch`:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py launch
```

`launch` runs four steps in order:

1. Build the site strictly with `python -m properdocs build --strict` into `test-results/verify-instances/<run>/site`. The run id is a timestamp such as `20261127-024015`, and the build takes about 15 seconds.
2. Start `tests/e2e/siteserver.py` detached on a free port so the server outlives your shell.
3. Wait for the server's `ready on http://127.0.0.1:<port>/mcp-azure-security-guide/` line.
4. Run the doctor.

The instance is ready when `launch` exits 0 and prints `Run <run> serves <url>`. Pass `--port 8700` to pin a port when you want to open the URL in another browser.

If the strict build fails, `launch` exits 1, prints the end of the log, and saves the full log at `test-results/verify/<run>/build.log`. CI runs the same strict build, so fix the build before you verify the site.

Each `launch` creates a new run with its own build, port, and folders, so several instances can run side by side. The other commands accept `--run <run>`. Without `--run`, they target the sole running instance and exit with an error if more than one exists. Always pass `--run` when another agent may be verifying in the same checkout.

## Doctor

Check an instance without modifying it by running `doctor`:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py doctor --run <run>
```

`doctor` is read-only. Run it first whenever anything looks wrong. It prints one line per check and exits 1 when any check fails:

| Check | Passes when | Recovery |
|---|---|---|
| `server process` | The PID in `instance.json` runs `siteserver.py` for this run's site | Run `cleanup`, then `launch`. |
| `serves this build` | The URL answers 200 with this run's `index.html`, byte for byte | Another process owns the port. Run `cleanup`, then `launch`. |
| `build is current` | `HEAD`, uncommitted changes, and untracked files under `docs`, `overrides`, `hooks`, `schema`, `icons`, `properdocs.yml`, and `requirements-docs.txt` match the launch hash | You edited site sources after launch. Run `cleanup`, then `launch`. |
| `Chromium` | Playwright launches Chromium | Run `python -m playwright install chromium`. |

`drive` and `snap` run the doctor first. They append its output to `doctor.log` in the evidence folder and exit 2 without driving if any check fails.

## Drive

Run one or more feature journeys, or pass `all` to run every journey:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py drive risk-page --run <run>
python .github/skills/verify-mcp-guide/scripts/verify.py drive all --run <run>
```

Each feature has a journey in `scripts/journeys.py` and a recipe in `features/`. Read [the feature map](features/README.md) before you drive, then drive every feature your change can affect:

| Feature | Verifies | Recipe |
|---|---|---|
| `search` | Ctrl+K opens search; risk ids, titles, and service names return the right page; no match; phone entry; shared `?q=` links | [search.md](features/search.md) |
| `risk-page` | The MCP03 banner, wide and narrow diagrams, text description, full-size SVG, status badge hover card, and related risks | [risk-page.md](features/risk-page.md) |
| `azure-services` | The catalog link, one section per service, `#key-vault` deep link, service details, and covering risks | [azure-services.md](features/azure-services.md) |
| `navigation` | Header tabs, two taps on a phone, old URL redirects, moved anchors, and the specification bar | [navigation.md](features/navigation.md) |
| `consent-and-feedback` | No Google request before consent, Google Analytics after Accept, the feedback vote, and Manage cookies | [consent-and-feedback.md](features/consent-and-feedback.md) |
| `copy-and-print` | Copy page as Markdown, printing a risk page, and ticking, keeping, printing, and resetting the baseline checklist | [copy-and-print.md](features/copy-and-print.md) |

A journey opens every page in a fresh browser context through `conftest.new_tab`. That context blocks every host except the local server and records each blocked request. Steps click, type key by key, press keys, and open URLs as a reader does. Each step compares the page against the repository data files and stops the journey at the first mismatch. `drive` exits 0 when every step passes and 1 when a step fails.

To capture a page that no journey covers, run `snap` with optional `--width`, `--height`, `--scheme`, `--full-page`, and `--name` flags:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py snap /mcp/azure-services/ --width 390 --scheme dark --full-page --run <run>
```

To verify a new behavior, update the journey and map together:

1. Add a function to `FEATURES` in `scripts/journeys.py`.
2. Call `journey.open(path, width=..., stubs=...)` to open each page and `journey.step(name, page, want=..., saw=..., ok=..., region=...)` once per observable result.
3. Add or update the matching feature file in `features/` in the same change.
4. Drive the journey until it passes.

When a behavior changes on purpose, update its journey and feature file together.

Use these stable handles from `overrides/`, `hooks/guide_lib/`, and `docs/javascripts/guide.js` instead of coordinates:

- Search opens from the header button named `Search documentation...`, or `Search...` below 1024 px, into the dialog named `Search`. Its searchbox is named `Search documentation`, its result links are the links in that dialog, and `sitefacts.SEARCH_RESULTS` holds its answer.
- Navigation landmarks are named `Tabs`, `Navigation`, `Table of contents` (`div#toc` with `role="navigation"`), and `Related pages`. The phone menu button is named `Toggle Menu` and opens the dialog named `Menu`.
- Risk banners use `header.g-banner--risk`. Diagrams use `figure#diagram-<name>` with `.g-diagram__art--wide` and `.g-diagram__art--narrow`.
- Hover cards open from `button.g-hovercard__trigger` (a status badge's is also `.g-badge__label`) into the `span.g-hovercard[popover]` its `popovertarget` names, which is also its `aria-describedby`.
- Page buttons are named `Copy page as Markdown` (omitted on the home page), `Reset progress` and `Restore progress` (under a page's last checklist), `Manage cookies`, `Yes`, and `No`. The feedback form is `form.g-feedback`.
- The pager under each page (`#bottom-navigation`) holds a link named `Previous: <title>` and a card named `Next: <title>`, which the next page's summary describes.

## Evidence

Evidence for a run lives in `test-results/verify/<run>/`, which `.gitignore` excludes from git. Each run records these files:

- `run.json` stores the run id, URL, PID, site folder, `HEAD`, and source hash at launch.
- `build.log` stores the strict build output.
- `doctor.log` appends one block each time `drive` or `snap` checks the instance.
- `<feature>/journey.md` pairs each step's expected and observed result and lists blocked or stubbed requests to other hosts. Driving the same feature again in one run writes `<feature>-2/`.
- `<feature>/NN-<step>.png` captures the viewport after each step, and `NN-<step>.aria.yml` captures the ARIA snapshot of the step's region.
- `copy-and-print/` also writes `copied-page.md`, `risk-page.pdf`, and `baseline.pdf`. `snaps/` stores `snap` output.

Hold every proof to these standards:

- Drive the real reader path without setting page state through scripts. Only two exceptions sit at the boundary with Microsoft's WCP consent script. `test_consent.STUBS` replaces that script, and the consent journey counts calls to the stub's `manageConsent`.
- Capture both the action and the resulting state. A final screenshot alone is not proof.
- Verify side effects beside visible state, including the `gtag` request, the `feedback` event in `window.dataLayer`, clipboard text, generated PDFs, redirect targets, and the SVG response.
- Keep Google blocked. The analytics property in `properdocs.yml` is the production property, so an unblocked run sends test hits to production.
- Report a failing step as a failure with its `journey.md` row. Never weaken a journey to make it pass. Keep a known product bug failing and list it under the feature's Gotchas.

## Cleanup

Stop the server and remove the temporary site directory with `cleanup`:

```powershell
python .github/skills/verify-mcp-guide/scripts/verify.py cleanup --run <run>
```

`cleanup` reads only the PID in `instance.json` and never stops processes by name. It checks the command line of that PID and stops the process only when it runs `siteserver.py` for this run's site. It waits up to 15 seconds for exit, checks that the URL no longer answers, and deletes `test-results/verify-instances/<run>/`. If the process does not exit within 15 seconds, `cleanup` keeps that folder and exits 1. Stop that PID yourself, then rerun `cleanup`.

`cleanup` never touches `test-results/verify/`. Read its `Evidence kept: test-results/verify/<run> (<n> files)` line to confirm the proof survived.

`cleanup` is safe to repeat, including after a failed run. With no instance left, it prints `No instance to clean up.` and exits 0. Pass `--all` to clean every instance in this checkout, including instances launched by another agent and folders left by a crashed launch.

## Helpers

The skill relies on two scripts and seven modules from `tests/e2e/`:

- `scripts/verify.py` runs `launch`, `doctor`, `drive`, `snap`, and `cleanup`. Run `verify.py <command> --help` to list every option.
- `scripts/journeys.py` defines the `Journey` recorder and one function per feature.
- The scripts import `siteserver`, `sitefacts`, `conftest.new_tab`, `test_consent` (`STUBS` and `GOOGLE`), `test_print` (`CHROME`), `test_layout` (`click_failure_reason` and `open_menu`), and `test_search` (`open_search`) from `tests/e2e/`. If you rename any of them, update these scripts in the same change.
