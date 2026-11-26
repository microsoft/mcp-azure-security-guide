# Cookie consent and feedback

The guide loads Google Analytics only after the reader consents through Microsoft's WCP cookie consent library. The `Was this page helpful?` question at the end of a page appears only while analytics is allowed. The footer's `Manage cookies` button appears only where consent is required.

## Sub-features

- `consent-blocked` keeps analytics, the feedback question, and `Manage cookies` off when the WCP library cannot load.
- `consent-required` shows `Accept` and `Manage cookies`, hides the feedback question, and sends nothing to Google before consent.
- `consent-accept` loads Google Analytics for the property in `mkdocs.yml` and shows the feedback question.
- `feedback-vote` hides the vote buttons, thanks the reader with a link to open a GitHub issue, and sends a `feedback` event.
- `consent-manage` opens the WCP consent manager from the footer and scrolls to the top.

## How to get to it (user POV)

- Open the first page to see the WCP banner at the top.
- Scroll to the end of any page except the home page to see the feedback question.
- Choose `Manage cookies` in the footer links.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Every request to another host is blocked. Steps after the first answer `wcp-consent.js` with `test_consent.STUBS` from `tests/e2e/test_consent.py`. That stub requires consent and renders an `Accept` button in `#cookie-banner`.
- Run `verify.py drive consent-and-feedback --run <run>`.

The journey runs these steps in order:

1. **Consent library blocked.** Open the MCP03 page without the stub and wait until the network is idle. `form.g-feedback` and the button named `Manage cookies` stay hidden. No request matches `test_consent.GOOGLE`.
2. **Consent required.** Open the same page with the stub. The button named `Accept` shows in `#cookie-banner`, and `Manage cookies` shows in the footer. `form.g-feedback` stays hidden, and no request goes to Google.
3. **Accept.** Choose `Accept`. The page requests `googletagmanager.com/gtag/js?id=G-830273XQ9E`, which matches `analytics_property` in `mkdocs.yml`. The journey records and blocks that request, and `form.g-feedback` shows.
4. **Vote.** Choose `Yes`. The vote buttons hide. `.g-feedback__thanks` shows a link named `Open a GitHub issue` whose URL starts with `https://github.com/microsoft/mcp-azure-security-guide/issues/new?title=`. `window.dataLayer` holds one `feedback` event with `{"page": "/mcp-azure-security-guide/mcp/mcp03-tool-poisoning/", "data": 1}`.
5. **Manage cookies.** Count calls to the stub's `siteConsent.manageConsent`, then choose `Manage cookies` in the footer. The stub records one call, and the page scrolls to the top.

## Gotchas

- Never let a verification run reach Google. `G-830273XQ9E` is the production property, and `conftest.new_tab` blocks it.
- The real WCP library requires consent only in some regions. The stub always requires consent, so the journey does not test a region where analytics starts at load and `Manage cookies` stays hidden.
- `gtag.js` never runs because it is blocked. The journey checks the `feedback` event in `window.dataLayer` instead of hits to `google-analytics.com`.
- The home page has no feedback question by design in `overrides/partials/feedback.html`. Use a content page.
- Counting `manageConsent` calls is the only page script the journey runs. It wraps the stub and never touches the site's code.
