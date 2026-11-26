from __future__ import annotations

import re

import pytest
from playwright.sync_api import TimeoutError

import sitefacts
from conftest import Stub

GOOGLE = re.compile(r"^https?://([^/]+\.)?(google[^/]*|gstatic\.com|doubleclick\.net)(:\d+)?/")
WCP_STUB = """
(() => {
  const categories = {Required: "Required", Analytics: "Analytics", SocialMedia: "SocialMedia", Advertising: "Advertising"};
  let consent = {Required: true, Analytics: false, SocialMedia: false, Advertising: false};
  const siteConsent = {
    isConsentRequired: true,
    getConsent: () => ({...consent}),
    getConsentFor: (category) => Boolean(consent[category]),
    manageConsent: () => {},
  };
  window.WcpConsent = {
    consentCategories: categories,
    themes: {light: {}, dark: {}, highContrast: {}},
    init(culture, placeholder, onInit, onConsentChanged) {
      const banner = typeof placeholder === "string" ? document.getElementById(placeholder) : placeholder;
      if (!banner) {
        onInit?.(new Error("WcpConsent: no element for the banner"));
        return;
      }
      const accept = document.createElement("button");
      accept.type = "button";
      accept.textContent = "Accept";
      accept.addEventListener("click", () => {
        consent = {Required: true, Analytics: true, SocialMedia: true, Advertising: true};
        accept.remove();
        onConsentChanged?.({...consent});
      });
      banner.append(accept);
      window.WcpConsent.siteConsent = siteConsent;
      onInit?.(undefined, siteConsent);
    },
  };
})();
"""
STUBS = {r"/wcp-consent\.js(\?|$)": Stub(content_type="text/javascript", body=WCP_STUB)}


def test_no_google_request_before_consent(open_tab):
    tab = open_tab("/", stubs=STUBS, wait="networkidle")

    google = [url for url in tab.off_origin_urls if GOOGLE.match(url)]
    assert not google, f"requests to Google before consent: {google}"


def test_analytics_loads_after_consent(open_tab):
    tab = open_tab("/", stubs=STUBS, wait="networkidle")
    gtag = f"googletagmanager.com/gtag/js?id={sitefacts.analytics_property()}"
    accept = tab.page.get_by_role("button", name="Accept")
    assert accept.is_visible(), "no consent banner: the site did not draw the WCP banner, so a reader cannot consent"

    try:
        with tab.page.expect_request(lambda request: gtag in request.url, timeout=5000):
            accept.click()
    except TimeoutError:
        pytest.fail(f"no request to {gtag} within 5 seconds of the reader accepting")
