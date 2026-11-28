# Cookie consent and feedback

The guide loads Google Analytics only after the reader consents through Microsoft's WCP cookie consent library. The `Was this page helpful?` prompt at the end of a page appears only while analytics is allowed, and the footer's `Manage cookies` button appears only where consent is required.

## Sub-features

This journey covers five behaviors:

- `consent-blocked` keeps analytics, the feedback prompt, and `Manage cookies` hidden when the WCP library cannot load.
- `consent-required` shows `Accept` and `Manage cookies`, hides the feedback prompt, and sends nothing to Google before consent.
- `consent-accept` loads Google Analytics for the property in `properdocs.yml` and shows the feedback prompt.
- `feedback-vote` hides the vote buttons, thanks the reader with a link to open a GitHub issue, and pushes a `feedback` event.
- `consent-manage` opens the WCP consent manager from the footer and scrolls to the top.

## How to get to it (user POV)

Readers interact with consent and feedback in three places:

- Open a page for the first time to see the WCP banner at the top.
- Scroll to the end of any page except the home page to see the feedback prompt.
- Choose `Manage cookies` in the footer links.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Every request to another host is blocked. Steps after the first answer `wcp-consent.js` with `test_consent.STUBS` from `tests/e2e/test_consent.py`, which requires consent and renders an `Accept` button in `#cookie-banner`.
- Run `verify.py drive consent-and-feedback --run <run>`.

The journey runs five steps in order:

1. **Consent library blocked.** Open the MCP03 page without the stub and wait for network idle. `form.g-feedback` and the button named `Manage cookies` stay hidden, and no request matches `test_consent.GOOGLE`.
2. **Consent required.** Open the same page with the stub. The button named `Accept` shows in `#cookie-banner`, `Manage cookies` shows in the footer, `form.g-feedback` stays hidden, and no request goes to Google.
3. **Accept.** Choose `Accept`. The page requests `googletagmanager.com/gtag/js?id=G-830273XQ9E`, which matches `analytics_property` in `properdocs.yml`. The journey records and blocks that request, and `form.g-feedback` shows.
4. **Vote.** Choose `Yes`. The vote buttons hide. `.g-feedback__thanks` shows a link named `Open a GitHub issue` whose URL starts with `https://github.com/microsoft/mcp-azure-security-guide/issues/new?title=`. `window.dataLayer` holds one `feedback` event with `{"page": "/mcp-azure-security-guide/mcp/mcp03-tool-poisoning/", "data": 1}`.
5. **Manage cookies.** Wrap the stub's `WcpConsent.siteConsent.manageConsent` to count calls, then choose `Manage cookies` in the footer. The stub records one call, and once the smooth scroll stops, `window.scrollY` is 0.

## Gotchas

Keep these limits in mind when driving consent and feedback:

- Never let a verification run reach Google. `G-830273XQ9E` is the production property, and `conftest.new_tab` blocks it.
- The real WCP library requires consent only in some regions. The stub always requires consent, so the journey does not test a region where analytics starts at load and `Manage cookies` stays hidden.
- `gtag.js` never runs because it is blocked. The journey checks the `feedback` event in `window.dataLayer` instead of network hits to `google-analytics.com`.
- The home page omits the feedback prompt by design in `overrides/partials/feedback.html`. Use a content page.
- Counting `manageConsent` calls is the only page script the journey runs. It wraps the stub and does not touch site code.
