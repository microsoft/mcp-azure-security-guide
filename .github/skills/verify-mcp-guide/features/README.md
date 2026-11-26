# MCP Azure Security Guide verification map

This folder documents what readers can do on the guide. Read this index before you drive the site, then follow the matching feature file. Each feature file describes one journey in `../scripts/journeys.py`, and `verify.py drive <feature> --run <run>` runs it.

## Baseline preconditions

- An instance from `verify.py launch` passes `verify.py doctor`. It serves a strict build of this checkout at `http://127.0.0.1:<port>/mcp-azure-security-guide/`.
- Chromium for the pinned Playwright is installed with `python -m playwright install chromium`.
- The site needs no seed data. The journeys read expected values from `mkdocs.yml`, `docs/data/*.yml`, `docs/diagrams/manifest.json`, and the Markdown through `tests/e2e/sitefacts.py`.
- Drive only an instance that your own run launched. Name it with `--run <run>`.

## Driving conventions

- Open every page with `journey.open()`, which calls `tests/e2e/conftest.new_tab`. Each call starts a fresh browser context with locale `en-US` and time zone `UTC`. The context blocks and records every request to another host unless a stub answers it.
- Prefer ARIA roles and accessible names, such as `get_by_role("button", name="Accept")`. Where an element has no name, use the guide's `g-*` classes from `overrides/` and `hooks/guide_lib/`, or Material's `md-*` classes.
- Click, type key by key, press keys, and open URLs as a reader does. Do not set page state through scripts, except for the boundary stubs named in a feature file.
- Use 1280 by 800 for desktop, 1440 by 900 for wide diagrams, and 390 by 844 for a phone.
- Start each journey from a fresh context. No journey changes the site, so no reset is needed between drives.

## Proof and skip reporting

- Each step saves `NN-<step>.png` for the viewport after the action and `NN-<step>.aria.yml` for the ARIA snapshot of the step's region. It also adds a row to `journey.md` with the expected result, the observed result, and PASS or FAIL.
- Side effects write their own artifacts. These include `copied-page.md`, `risk-page.pdf`, `baseline.pdf`, and the list of blocked requests at the end of `journey.md`.
- A journey stops at its first failed step and `drive` exits 1. Report that row verbatim. A step that cannot run, such as a missing handle, leaves `NN-error.png` and a FAIL row.
- Do not report an entry point as verified if you proved it through a different entry point.
- A known product bug keeps its step failing and stays listed under the feature's Gotchas with the commit where it was seen.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph that describes the reader-visible behavior. Four H2 sections follow in this order:

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every entry point a reader uses.
3. `Driving it with verify.py` starts with `Preconditions:`. Numbered steps follow, one for each step in `journey.md`. Each step pairs one reader action with its handle and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

Keep implementation detail out of the map. Name only reader paths, stable handles, required state, commands, and observable proof.

## Features

- [Search](search.md) covers keyboard and phone entry, risk and service queries, no match, opening a result, and shared `?q=` links.
- [Risk page](risk-page.md) covers the MCP03 banner, wide and narrow diagrams, the capability note popover, and related risks.
- [Azure services catalog](azure-services.md) covers the menu link, catalog sections, deep links, service details, and covering risks.
- [Navigation](navigation.md) covers header tabs, the phone menu, old URL redirects, moved anchors, and the specification bar.
- [Cookie consent and feedback](consent-and-feedback.md) covers analytics gating, the consent banner, the feedback vote, and Manage cookies.
- [Copy page and print](copy-and-print.md) covers Copy page as Markdown, printing a risk page, and the baseline checklist.
