// Site behaviour for the MCP Azure Security Guide. No dependencies.
// Runs once per document load; per-page work runs on Material's document$, so instant navigation works too.
(function () {
  "use strict";

  function readJson(id) {
    var element = document.getElementById(id);
    if (!element) return null;
    try {
      return JSON.parse(element.textContent);
    } catch (error) {
      return null;
    }
  }

  var config = readJson("guide-config") || {};
  var property = config.analytics || "";

  // Microsoft cookie consent (WCP). site stays null until the library answers, so analytics stays off
  // when the library is blocked, fails to load, or reports an error.
  var site = null;

  function consentRequired() {
    return site !== null && site.isConsentRequired;
  }

  function analyticsAllowed() {
    return site !== null && (!site.isConsentRequired || site.getConsentFor(WcpConsent.consentCategories.Analytics) === true);
  }

  function loadAnalytics() {
    if (window.gtag) return;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () {
      window.dataLayer.push(arguments);
    };
    window.gtag("js", new Date());
    window.gtag("config", property);
    var script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(property);
    document.head.appendChild(script);
  }

  function clearAnalyticsCookies() {
    var domains = location.hostname.split(".").map(function (_, index, parts) {
      return parts.slice(index).join(".");
    });
    document.cookie.split(";").forEach(function (cookie) {
      var name = cookie.split("=")[0].trim();
      if (name.indexOf("_ga") !== 0) return;
      document.cookie = name + "=; Max-Age=0; path=/";
      domains.forEach(function (domain) {
        document.cookie = name + "=; Max-Age=0; path=/; domain=" + domain;
      });
    });
  }

  function track() {
    if (window.gtag && analyticsAllowed()) window.gtag.apply(null, arguments);
  }

  // Controls that depend on consent; instant navigation replaces them with hidden copies on every page.
  function render() {
    document.querySelectorAll(".g-footer-links__cookies").forEach(function (button) {
      button.hidden = !consentRequired();
    });
    document.querySelectorAll(".g-feedback").forEach(function (form) {
      form.hidden = !analyticsAllowed();
    });
  }

  function applyConsent() {
    if (property) {
      var allowed = analyticsAllowed();
      window["ga-disable-" + property] = !allowed;
      if (allowed) loadAnalytics();
      else clearAnalyticsCookies();
    }
    render();
  }

  function initConsent() {
    if (!window.WcpConsent) return;
    var banner = document.getElementById("cookie-banner");
    if (!banner) {
      banner = document.createElement("div");
      banner.id = "cookie-banner";
      document.body.insertBefore(banner, document.body.firstChild);
    }
    var themes = WcpConsent.themes || {};
    var dark = document.body.getAttribute("data-md-color-scheme") === "slate";
    try {
      WcpConsent.init(
        "en-US",
        banner,
        function (error, consent) {
          if (error) return;
          site = consent;
          applyConsent();
        },
        applyConsent,
        dark ? themes.dark : themes.light
      );
    } catch (error) {
      site = null;
    }
  }

  function manageCookies() {
    if (site === null) return;
    site.manageConsent();
    window.scrollTo(0, 0);
  }

  function sendFeedback(button) {
    var form = button.closest(".g-feedback");
    track("event", "feedback", { page: location.pathname, data: Number(button.getAttribute("data-value")) });
    form.querySelectorAll(".g-feedback__button").forEach(function (each) {
      each.hidden = true;
    });
    var thanks = form.querySelector(".g-feedback__thanks");
    thanks.hidden = false;
    thanks.tabIndex = -1;
    thanks.focus();
  }

  function currentAnchor() {
    try {
      return decodeURIComponent(location.hash.slice(1));
    } catch (error) {
      return location.hash.slice(1);
    }
  }

  // The hook writes a map of anchors that moved off this page; follow it when the URL names one.
  function followMovedAnchor() {
    var moved = readJson("guide-moved-anchors");
    var anchor = currentAnchor();
    if (moved && anchor && Object.prototype.hasOwnProperty.call(moved, anchor)) {
      location.replace(new URL(moved[anchor], location.href).href);
    }
  }

  var firstPage = true;

  function onPage() {
    // The first page view goes out with the config call in loadAnalytics.
    if (!firstPage) track("config", property, { page_path: location.pathname });
    firstPage = false;
    render();
    followMovedAnchor();
  }

  document.addEventListener("click", function (event) {
    var target = event.target instanceof Element ? event.target : null;
    if (!target) return;
    if (target.closest(".g-footer-links__cookies")) manageCookies();
    var vote = target.closest(".g-feedback__button");
    if (vote) sendFeedback(vote);
  });

  document.addEventListener("focusout", function (event) {
    var input = event.target;
    if (input instanceof HTMLInputElement && input.classList.contains("md-search__input") && input.value) {
      track("event", "search", { search_term: input.value });
    }
  });

  window.addEventListener("hashchange", followMovedAnchor);

  initConsent();
  if (window.document$) window.document$.subscribe(onPage);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", onPage);
  else onPage();
})();
