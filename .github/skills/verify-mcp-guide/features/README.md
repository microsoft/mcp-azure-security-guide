# MCP Azure Security Guide verification map

This directory describes what readers can do on the guide. Read this index before you drive the site, then follow the matching feature file. Each feature file maps one-to-one to a journey in `../scripts/journeys.py`, and `verify.py drive <feature> --run <run>` runs it.

## Baseline preconditions

Confirm these conditions before driving any feature:

- An instance started by `verify.py launch` passes `verify.py doctor` and serves a strict build of this checkout at `http://127.0.0.1:<port>/mcp-azure-security-guide/`.
- Chromium for the pinned Playwright version is installed with `python -m playwright install chromium`.
- No seed data is required. The journeys read expected values from `properdocs.yml`, `docs/data/*.yml`, `docs/diagrams/manifest.json`, and the Markdown files through `tests/e2e/sitefacts.py`.
- Target only an instance your own run launched, named with `--run <run>`.

## Driving conventions

Follow these conventions in every journey:

- Open every page with `journey.open()`, which calls `tests/e2e/conftest.new_tab`. Each call starts a fresh browser context with locale `en-US` and time zone `UTC` that blocks and records every request to another host unless a stub answers it.
- Prefer ARIA roles and accessible names, such as `get_by_role("button", name="Accept")`. Where an element has no accessible name, use the guide's `g-*` classes from `overrides/` and `hooks/guide_lib/`, or the theme handles in `tests/e2e/sitefacts.py`.
- Click, type key by key, press keys, and open URLs as a reader does. Do not set page state through scripts, except for the boundary stubs named in a feature file.
- Use 1280 by 800 for desktop, 1440 by 900 for wide diagrams, and 390 by 844 for a phone.
- Start each journey from a fresh context. Because no journey mutates the site, no reset is needed between drives.

## Proof and skip reporting

Every drive follows these evidence rules:

- Each step saves `NN-<step>.png` for the viewport after the action, saves `NN-<step>.aria.yml` for the ARIA snapshot of the step's region, and adds a row to `journey.md` with expected result, observed result, and `PASS` or `FAIL`.
- Side effects write their own artifacts: `copied-page.md`, `risk-page.pdf`, `baseline.pdf`, and the list of blocked or stubbed requests at the end of `journey.md`.
- A journey stops at its first failed step and `drive` exits 1. Report that row verbatim. A step that cannot run, such as a missing handle, leaves `NN-error.png` and a `FAIL` row.
- Do not report an entry point as verified if you reached the page through a different entry point.
- Keep a known product bug failing and list it under the feature's Gotchas with the commit where you observed it.

## Feature entry contract

Each feature file begins with an H1 title and one paragraph that states the reader-visible behavior. Four H2 sections follow in this order:

1. `Sub-features` lists short IDs with one line per behavior.
2. `How to get to it (user POV)` lists every entry point a reader uses.
3. `Driving it with verify.py` starts with `Preconditions:`, followed by one numbered step per `journey.md` row that pairs one reader action with its handle and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

Keep implementation detail out of the map. Name only reader paths, stable handles, required state, commands, and observable proof.

## Features

Six feature recipes cover these interactive behaviors:

- [Search](search.md) covers keyboard and phone entry, risk and service queries, no match, opening a result, and shared `?q=` links.
- [Risk page](risk-page.md) covers the MCP03 banner, wide and narrow diagrams, the capability note popover, and related risks.
- [Azure services catalog](azure-services.md) covers the menu link, catalog sections, deep links, service details, and covering risks.
- [Navigation](navigation.md) covers header tabs, the phone menu, old URL redirects, moved anchors, and the specification bar.
- [Cookie consent and feedback](consent-and-feedback.md) covers analytics gating, the consent banner, the feedback vote, and Manage cookies.
- [Copy page and print](copy-and-print.md) covers Copy page as Markdown, printing a risk page, and ticking, keeping, printing, and resetting the baseline checklist.
