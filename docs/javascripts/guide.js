(function () {
  "use strict";

  function readJson(id) {
    var element = document.getElementById(id);
    if (!element) return null;
    try {
      return JSON.parse(element.getAttribute("data-json") || element.textContent);
    } catch (error) {
      return null;
    }
  }

  var config = readJson("guide-config") || {};
  var property = config.analytics || "";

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
    var dark = document.documentElement.classList.contains("dark");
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

  function followMovedAnchor() {
    var moved = readJson("guide-moved-anchors");
    var anchor = currentAnchor();
    if (moved && anchor && Object.prototype.hasOwnProperty.call(moved, anchor)) {
      location.replace(new URL(moved[anchor], location.href).href);
    }
  }

  // Search loads its worker on first intent (opening search, focusing its box, Ctrl+K, or a ?q= URL) via the inline
  // bootstrap in overrides/templates/search.html. Once guide.js runs, it drives debounced querying, immediate clearing
  // below min_search_length, replaying the current query when the index becomes ready, and closing on result clicks.
  function joinSearchUrl(base, path) {
    if (path.charAt(0) === "/") return path;
    return base.charAt(base.length - 1) === "/" ? base + path : base + "/" + path;
  }

  function initSearch() {
    var state = window.__guideSearch;
    if (!state || !state.dialog || !state.input || !state.results) return;
    var dialog = state.dialog;
    var input = state.input;
    var results = state.results;
    var timer = 0;

    function minLength() {
      return state.config && state.config.min_search_length ? state.config.min_search_length : 3;
    }

    function currentQuery() {
      return input.value.trim();
    }

    function clearResults() {
      results.textContent = "";
    }

    function renderResults(items) {
      if (currentQuery().length < minLength()) {
        clearResults();
        return;
      }
      clearResults();
      if (!items || !items.length) {
        var empty = document.createElement("p");
        empty.textContent = results.getAttribute("data-no-results-text") || "No results found";
        results.appendChild(empty);
        return;
      }
      var root = typeof base_url !== "undefined" ? base_url : ".";
      var fragment = document.createDocumentFragment();
      items.forEach(function (item) {
        var article = document.createElement("article");
        var heading = document.createElement("h3");
        var link = document.createElement("a");
        link.href = joinSearchUrl(root, item.location);
        link.textContent = item.title;
        heading.appendChild(link);
        var summary = document.createElement("p");
        summary.textContent = item.summary;
        article.appendChild(heading);
        article.appendChild(summary);
        fragment.appendChild(article);
      });
      results.appendChild(fragment);
    }

    function postQuery(query) {
      if (!state.worker || !state.ready) return;
      state.worker.postMessage({ query: query + "^10 " + query + "* " + query + "~1" });
    }

    function runNow() {
      clearTimeout(timer);
      if (!state.ready) {
        state.showLoading();
        return;
      }
      var query = currentQuery();
      if (query.length < minLength()) {
        clearResults();
        return;
      }
      postQuery(query);
    }

    state.onInput = function () {
      clearTimeout(timer);
      if (!state.ready) {
        state.showLoading();
        return;
      }
      var query = currentQuery();
      if (query.length < minLength()) {
        clearResults();
        return;
      }
      timer = setTimeout(function () {
        var latest = currentQuery();
        if (latest.length < minLength()) clearResults();
        else postQuery(latest);
      }, 300);
    };

    state.onMessage = function (event) {
      if (!event.data) return;
      if (event.data.allowSearch) {
        runNow();
      } else if (event.data.results) {
        renderResults(event.data.results);
      }
    };

    results.addEventListener("click", function (event) {
      var target = event.target instanceof Element ? event.target : null;
      if (target && target.closest("a[href]")) dialog.close();
    });

    if (state.ready) runNow();
  }

  var BLOCK = /^(ADDRESS|ARTICLE|ASIDE|BLOCKQUOTE|DD|DETAILS|DIV|DL|DT|FIELDSET|FIGCAPTION|FIGURE|FOOTER|FORM|H[1-6]|HEADER|HR|LI|MAIN|NAV|OL|P|PRE|SECTION|SUMMARY|TABLE|UL)$/;
  var SKIP =
    "script, style, template, noscript, button:not(.g-hovercard__trigger), input, select, textarea, iframe, svg, " +
    "canvas, form, [hidden], [aria-hidden='true'], .headerlink, .footnote-backref, .g-banner__eyebrow, .g-checklist";

  function tidy(text) {
    return text.replace(/[ \t]+/g, " ").replace(/ ?\n ?/g, "\n").trim();
  }

  function backticks(text, minimum) {
    var longest = (text.match(/`+/g) || []).reduce(function (most, run) {
      return Math.max(most, run.length);
    }, 0);
    return "`".repeat(Math.max(minimum, longest + 1));
  }

  function surround(text, before, after) {
    var parts = text.match(/^(\s*)([\s\S]*?)(\s*)$/);
    return parts[2] ? parts[1] + before + parts[2] + after + parts[3] : text;
  }

  function quote(text) {
    return text
      .split("\n")
      .map(function (line) {
        return line ? "> " + line : ">";
      })
      .join("\n");
  }

  function inline(node) {
    if (node.nodeType === Node.TEXT_NODE) return node.data.replace(/\s+/g, " ");
    if (node.nodeType !== Node.ELEMENT_NODE || node.matches(SKIP)) return "";
    if (BLOCK.test(node.tagName)) return " " + blocks(node).join(" ") + " ";
    if (node.tagName === "BR") return "\n";
    if (node.tagName === "IMG") return node.alt ? "![" + node.alt + "](" + node.src + ")" : "";
    if (node.tagName === "CODE") {
      var code = node.textContent.replace(/\s+/g, " ");
      var ticks = backticks(code, 1);
      var pad = /^`|`$/.test(code) ? " " : "";
      return ticks + pad + code + pad + ticks;
    }
    var text = Array.prototype.map.call(node.childNodes, inline).join("");
    if (/^(STRONG|B)$/.test(node.tagName)) return surround(text, "**", "**");
    if (/^(EM|I)$/.test(node.tagName)) return surround(text, "*", "*");
    if (/^(DEL|S)$/.test(node.tagName)) return surround(text, "~~", "~~");
    if (node.tagName === "A" && node.getAttribute("href") && !node.classList.contains("glightbox")) {
      return surround(text, "[", "](" + node.href + ")");
    }
    // A hover card follows its trigger in parentheses, as it prints.
    if (node.classList.contains("g-hovercard")) return surround(text, " (", ")");
    return text;
  }

  function blocks(node, except) {
    var out = [];
    var run = "";
    function flush() {
      if (tidy(run)) out.push(tidy(run));
      run = "";
    }
    node.childNodes.forEach(function (child) {
      if (child === except) return;
      if (child.nodeType === Node.ELEMENT_NODE && BLOCK.test(child.tagName)) {
        flush();
        if (!child.matches(SKIP)) {
          block(child).forEach(function (text) {
            if (text) out.push(text);
          });
        }
      } else {
        run += inline(child);
      }
    });
    flush();
    return out;
  }

  function block(element) {
    var tag = element.tagName;
    if (/^H[1-6]$/.test(tag)) return ["#".repeat(Number(tag[1])) + " " + tidy(blocks(element).join(" "))];
    if (tag === "PRE") return [codeBlock(element)];
    if (tag === "UL" || tag === "OL") return [list(element)];
    if (tag === "TABLE" && element.classList.contains("highlighttable")) return [codeBlock(element.querySelector("td.code pre"))];
    if (tag === "TABLE") return [table(element)];
    if (tag === "HR") return ["---"];
    if (tag === "BLOCKQUOTE") return [quote(blocks(element).join("\n\n"))];
    if (tag === "DL") return [definitions(element)];
    if (tag === "DETAILS") return [callout(element, element.querySelector(":scope > summary"))];
    if (element.classList.contains("admonition")) return [callout(element, element.querySelector(":scope > .admonition-title"))];
    if (element.classList.contains("tabbed-set")) return tabs(element);
    return blocks(element);
  }

  function codeBlock(pre) {
    var code = (pre.querySelector("code") || pre).cloneNode(true);
    code.querySelectorAll(".linenos, button").forEach(function (node) {
      node.remove();
    });
    var text = code.textContent.replace(/\n$/, "");
    var holder = pre.closest("[class*='language-']");
    var language = holder ? (holder.className.match(/language-([\w#+-]+)/) || ["", ""])[1] : "";
    var ticks = backticks(text, 3);
    return ticks + language + "\n" + text + "\n" + ticks;
  }

  function list(element) {
    var number = element.tagName === "OL" ? element.start : null;
    return Array.prototype.filter
      .call(element.children, function (item) {
        return item.tagName === "LI";
      })
      .map(function (item) {
        var marker = number === null ? "- " : number++ + ". ";
        var box = item.querySelector(":scope > input[type=checkbox], :scope > label > input[type=checkbox]");
        var text = blocks(item).reduce(function (all, part) {
          return all ? all + (/^(\d+\. |- )/.test(part) ? "\n" : "\n\n") + part : part;
        }, "");
        if (box) text = (box.checked ? "[x] " : "[ ] ") + text;
        return marker + text.replace(/\n(?=.)/g, "\n" + " ".repeat(marker.length));
      })
      .join("\n");
  }

  function table(element) {
    var rows = Array.from(element.rows);
    if (!rows.length) return "";
    var width = Math.max.apply(null, rows.map(function (row) {
      return row.cells.length;
    }));
    function line(values) {
      return "| " + Array.from({ length: width }, function (_, index) {
        return values[index] || "";
      }).join(" | ") + " |";
    }
    function cells(row) {
      return Array.from(row.cells, function (cell) {
        return blocks(cell).join(" ").replace(/\n+/g, " ").replace(/\|/g, "\\|");
      });
    }
    var lines = [line(cells(rows[0])), line(Array(width).fill("---"))];
    return lines.concat(rows.slice(1).map(function (row) {
      return line(cells(row));
    })).join("\n");
  }

  function definitions(element) {
    return Array.from(element.children, function (child) {
      var text = blocks(child).join("\n\n");
      return child.tagName === "DD" ? ":   " + text.replace(/\n(?=.)/g, "\n    ") : text;
    }).join("\n");
  }

  function callout(element, title) {
    var heading = title ? tidy(blocks(title).join(" ")) : "";
    return quote((heading ? "**" + heading + "**\n\n" : "") + blocks(element, title).join("\n\n"));
  }

  function tabs(element) {
    var panels = element.querySelectorAll(":scope > .tabbed-content");
    var out = [];
    element.querySelectorAll(":scope > label").forEach(function (label, index) {
      out.push("**" + tidy(label.textContent) + "**");
      if (panels[index]) out.push.apply(out, blocks(panels[index]));
    });
    return out;
  }

  function pageMarkdown() {
    var markdown = blocks(document.querySelector("article .typography")).join("\n\n");
    var source = "Source: " + location.href.split("#")[0];
    var title = markdown.match(/^# .*$/m);
    if (!title) return source + "\n\n" + markdown + "\n";
    return markdown.replace(title[0], function (heading) {
      return heading + "\n\n" + source;
    }) + "\n";
  }

  var statusTimer = 0;

  function announce(message) {
    var status = document.querySelector(".g-copy-page__status");
    if (!status) return;
    status.textContent = message;
    clearTimeout(statusTimer);
    statusTimer = setTimeout(function () {
      status.textContent = "";
    }, 4000);
  }

  function copyPage() {
    navigator.clipboard.writeText(pageMarkdown()).then(
      function () {
        announce("Page copied as Markdown");
      },
      function () {
        announce("Could not copy the page");
      }
    );
  }

  // Every task list on a page makes one checklist. The page keeps its ticks in localStorage under its path, each tick
  // named by its item's text (the aria-label the build gives each box), so moving an item keeps its tick and
  // rewording it clears the tick. When storage is blocked or full, the boxes still work for the visit and the progress
  // line says so.
  var CHECKLIST_KEY = "guide.checklist:";
  var PROGRESS = "{done} of {total} done";
  var PROGRESS_ALL = "All {total} done";
  var RESET = "Reset progress";
  var RESTORE = "Restore progress";
  var NOT_SAVED = "Progress is not saved and resets on reload";

  function storage() {
    try {
      return window.localStorage;
    } catch (error) {
      return null;
    }
  }

  // The item names a page saved, or null when it saved none or the value is not a list of names.
  function savedTicks(store, key) {
    try {
      var ticks = JSON.parse(store.getItem(key));
      return Array.isArray(ticks)
        ? ticks.filter(function (tick) {
            return typeof tick === "string";
          })
        : null;
    } catch (error) {
      return null;
    }
  }

  function saveTicks(store, key, ticks) {
    try {
      if (ticks === null) store.removeItem(key);
      else store.setItem(key, JSON.stringify(ticks));
      return true;
    } catch (error) {
      return false;
    }
  }

  function initChecklist() {
    var boxes = document.querySelectorAll("article .typography .task-list-control > input[type=checkbox]");
    if (!boxes.length) return;
    var store = storage();
    var key = CHECKLIST_KEY + location.pathname.replace(/index\.html$/, "");
    var copies = {};
    var items = Array.prototype.map.call(boxes, function (box) {
      var name = box.getAttribute("aria-label") || "";
      copies[name] = (copies[name] || 0) + 1;
      return { box: box, row: box.closest(".task-list-item"), name: copies[name] > 1 ? name + " #" + copies[name] : name };
    });
    // The ticks the reset button removed, which the same button restores until the reader ticks a box again.
    var cleared = null;
    var saved = store !== null;
    var pressedAt = null;
    var byKeyboard = false;

    var line = document.createElement("div");
    line.className = "g-checklist";
    line.innerHTML =
      '<div class="g-checklist__status" role="status"><span></span> <span hidden></span></div>' +
      '<button type="button" class="ghost g-checklist__reset"></button>';
    var count = line.querySelector(".g-checklist__status > span");
    var note = line.querySelector(".g-checklist__status > span + span");
    var button = line.querySelector("button");

    function ticked() {
      return items
        .filter(function (item) {
          return item.box.checked;
        })
        .map(function (item) {
          return item.name;
        });
    }

    // Sets every box at once, without motion: to the named ticks, or to the page's own ticks when there are none.
    function show(ticks) {
      items.forEach(function (item) {
        item.row.removeAttribute("data-motion");
        item.box.checked = ticks ? ticks.indexOf(item.name) !== -1 : item.box.defaultChecked;
      });
    }

    function save() {
      var untouched = items.every(function (item) {
        return item.box.checked === item.box.defaultChecked;
      });
      saved = saveTicks(store, key, untouched ? null : ticked());
    }

    function render() {
      var done = ticked().length;
      count.textContent = (done === items.length ? PROGRESS_ALL : PROGRESS)
        .replace("{done}", done)
        .replace("{total}", items.length);
      note.textContent = saved ? "" : NOT_SAVED;
      note.hidden = saved;
      button.textContent = cleared ? RESTORE : RESET;
      button.hidden = !cleared && !done;
      line.setAttribute("data-done", done);
    }

    function sync() {
      cleared = null;
      show(savedTicks(store, key));
      render();
    }

    sync();
    var list = items[items.length - 1].row.parentElement;
    while (list.parentElement.closest(".task-list-item")) list = list.parentElement.closest(".task-list-item").parentElement;
    list.after(line);

    // A tick made with a pointer moves; one made with a key does not.
    items.forEach(function (item) {
      item.box.addEventListener("change", function () {
        item.row.toggleAttribute("data-motion", !byKeyboard);
        cleared = null;
        save();
        render();
      });
    });

    button.addEventListener("click", function () {
      if (cleared) {
        show(cleared);
        cleared = null;
      } else {
        cleared = ticked();
        show([]);
      }
      save();
      render();
    });

    // A click on a row's text ticks its box, as a click on a label would, unless it lands on a link, in a nested
    // list, or at the end of a drag that selects text.
    document.addEventListener("click", function (event) {
      var target = event.target instanceof Element ? event.target : null;
      var row = target && target.closest("a, button, input, label, summary, ul, ol, .task-list-item");
      if (!row || !row.classList.contains("task-list-item")) return;
      if (pressedAt && Math.max(Math.abs(event.clientX - pressedAt.x), Math.abs(event.clientY - pressedAt.y)) > 6) return;
      items.forEach(function (item) {
        if (item.row === row) item.box.click();
      });
    });

    document.addEventListener(
      "pointerdown",
      function (event) {
        pressedAt = { x: event.clientX, y: event.clientY };
        byKeyboard = false;
      },
      true
    );
    document.addEventListener(
      "keydown",
      function () {
        byKeyboard = true;
      },
      true
    );
    // iOS Safari applies :active, which sinks a box on a press, only on a page with a touch listener.
    document.addEventListener("touchstart", function () {}, { passive: true });
    window.addEventListener("storage", function (event) {
      if (event.key === key || event.key === null) sync();
    });
    window.addEventListener("pageshow", function (event) {
      if (event.persisted) sync();
    });
  }

  // A block that scrolls needs a tab stop, or a keyboard cannot scroll it. shadcn gives none to its code blocks,
  // which scroll down past their maximum height as well as sideways, or to its table wrappers, so each page view
  // marks both.
  var SCROLLERS = ".typography .codehilite pre, .typography .table-wrapper";

  // Reads every size before it writes any tab stop, so marking a long page costs one layout, not one per block.
  function markScrollers(elements) {
    var wide = elements.map(function (element) {
      return element.scrollWidth > element.clientWidth || element.scrollHeight > element.clientHeight;
    });
    elements.forEach(function (element, index) {
      if (wide[index]) element.tabIndex = 0;
      else element.removeAttribute("tabindex");
    });
  }

  var resizes = window.ResizeObserver
    ? new ResizeObserver(function (entries) {
        markScrollers(
          entries.map(function (entry) {
            return entry.target;
          })
        );
      })
    : null;

  // A ResizeObserver reports each block when observing starts and whenever its box resizes, as when a screen rotates
  // or a content tab opens. A font that arrives widens the text in a block without resizing the block, so the load
  // event, which waits for the fonts the page has asked for, marks every block again.
  function watchScrollers() {
    var elements = Array.prototype.slice.call(document.querySelectorAll(SCROLLERS));
    if (resizes) {
      elements.forEach(function (element) {
        resizes.observe(element);
      });
    }
    window.addEventListener("load", function () {
      markScrollers(elements);
    });
  }

  // Keep the phone menu flush under the header when open, as a fallback if the inline script in bottom_sidebar.html
  // did not already wire it.
  function placeMenu() {
    var menu = document.getElementById("bottom-sidebar");
    var header = document.querySelector(".g-header");
    if (menu && menu.open && header) {
      menu.style.setProperty("--g-menu-top", Math.max(0, header.getBoundingClientRect().bottom) + "px");
    }
  }

  // The theme turns its Menu button back from X only for a button id that its header does not use, and not at all
  // when Escape closes the menu.
  function watchMenu() {
    var menu = document.getElementById("bottom-sidebar");
    var button = document.getElementById("burger-button");
    if (!menu || !button || menu.dataset.menuWired === "true") return;
    menu.addEventListener("close", function () {
      button.setAttribute("data-state", "closed");
    });
  }

  // Keeps the active table-of-contents link inside the sticky scroll container (respecting reduced motion) and fades
  // the bottom edge whenever links overflow below the container's bottom.
  function watchToc() {
    var toc = document.getElementById("toc");
    if (!toc) return;

    function updateFade() {
      var last = toc.querySelector("a:last-of-type");
      var overflows = last ? last.getBoundingClientRect().bottom > toc.getBoundingClientRect().bottom - 2 : false;
      if (overflows) toc.setAttribute("data-overflow-bottom", "true");
      else toc.removeAttribute("data-overflow-bottom");
    }

    function revealActive() {
      var active = toc.querySelector('a[data-active="true"]');
      if (!active) return;
      var tocRect = toc.getBoundingClientRect();
      if (!tocRect.height) return;
      var linkRect = active.getBoundingClientRect();
      var topPad = 36;
      var bottomPad = 56;
      var target = null;
      if (linkRect.top < tocRect.top + topPad) {
        target = toc.scrollTop + (linkRect.top - tocRect.top - topPad);
      } else if (linkRect.bottom > tocRect.bottom - bottomPad) {
        target = toc.scrollTop + (linkRect.bottom - tocRect.bottom + bottomPad);
      }
      if (target === null) return;
      var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      toc.scrollTo({ top: Math.max(0, target), behavior: reduced ? "instant" : "smooth" });
    }

    var observer = new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i++) {
        var el = mutations[i].target;
        if (el instanceof Element && el.getAttribute("data-active") === "true") {
          revealActive();
          break;
        }
      }
    });
    observer.observe(toc, { subtree: true, attributes: true, attributeFilter: ["data-active"] });

    toc.addEventListener("scroll", updateFade, { passive: true });
    window.addEventListener("resize", updateFade);
    updateFade();
    revealActive();
  }

  // Hover cards. A trigger is a button whose popovertarget names the native popover card right after it
  // (overrides/partials/guide/hovercard.html). A click or tap opens and pins the card natively, and the browser
  // closes it on Escape or a click outside. A mouse resting on the trigger or the card opens it after a short wait,
  // or at once and without its animation while another card is open, and leaving both closes it unless it is pinned or
  // holds the focus. Keyboard focus on the trigger opens it without the animation, and focus leaving the trigger and
  // the card closes it. Without CSS anchor positioning the card is placed here, under its trigger or above it, inside
  // the viewport.
  var HOVER_OPEN_MS = 300;
  var HOVER_CLOSE_MS = 200;
  var CARD_GAP = 6;
  var CARD_EDGE = 8;
  var anchored = window.CSS && CSS.supports("position-area: bottom");
  var hoverTimer = 0;
  var pinnedCard = null;

  function hoverCard(target) {
    if (!(target instanceof Element)) return null;
    var card = target.closest(".g-hovercard");
    var trigger = card ? card.previousElementSibling : target.closest(".g-hovercard__trigger");
    card = card || (trigger && trigger.nextElementSibling);
    return card && card.matches(".g-hovercard") && trigger ? { trigger: trigger, card: card } : null;
  }

  function isOpen(card) {
    return card.matches(":popover-open");
  }

  function openCard(parts, instant) {
    clearTimeout(hoverTimer);
    if (isOpen(parts.card)) return;
    parts.card.toggleAttribute("data-instant", !!instant);
    parts.card.showPopover({ source: parts.trigger });
  }

  function closeCard(card) {
    clearTimeout(hoverTimer);
    if (isOpen(card)) card.hidePopover();
  }

  function holdsFocus(parts) {
    var focused = document.activeElement;
    return focused === parts.trigger || parts.card.contains(focused);
  }

  function placeCard(card) {
    var box = card.previousElementSibling.getBoundingClientRect();
    var viewport = document.documentElement;
    card.style.inset = "auto";
    card.style.margin = "0";
    var width = card.offsetWidth;
    var height = card.offsetHeight;
    var below = box.bottom + CARD_GAP;
    var above = box.top - CARD_GAP - height;
    var top = below + height > viewport.clientHeight - CARD_EDGE && above >= CARD_EDGE ? above : below;
    var centered = box.left + box.width / 2 - width / 2;
    var left = Math.max(CARD_EDGE, Math.min(centered, viewport.clientWidth - CARD_EDGE - width));
    card.toggleAttribute("data-above", top === above);
    card.style.top = top + "px";
    card.style.left = left + "px";
  }

  function placeOpenCard() {
    var card = document.querySelector(".g-hovercard:popover-open");
    if (card) placeCard(card);
  }

  // Compares middles, which the enter animation's scale and rise never carry past each other.
  function isAbove(card) {
    var box = card.getBoundingClientRect();
    var trigger = card.previousElementSibling.getBoundingClientRect();
    return box.top + box.bottom < trigger.top + trigger.bottom;
  }

  function watchHoverCards() {
    var mouse = function (event) {
      return event.pointerType === "mouse" || event.pointerType === "pen";
    };
    document.addEventListener("pointerover", function (event) {
      var parts = mouse(event) && hoverCard(event.target);
      if (!parts) return;
      clearTimeout(hoverTimer);
      if (isOpen(parts.card)) return;
      var warm = document.querySelector(".g-hovercard:popover-open");
      hoverTimer = setTimeout(function () {
        openCard(parts, warm);
      }, warm ? 0 : HOVER_OPEN_MS);
    });
    document.addEventListener("pointerout", function (event) {
      var parts = mouse(event) && hoverCard(event.target);
      var into = hoverCard(event.relatedTarget);
      if (!parts || (into && into.card === parts.card)) return;
      clearTimeout(hoverTimer);
      if (pinnedCard === parts.card || holdsFocus(parts)) return;
      hoverTimer = setTimeout(function () {
        closeCard(parts.card);
      }, HOVER_CLOSE_MS);
    });
    document.addEventListener("focusin", function (event) {
      var parts = hoverCard(event.target);
      if (parts && event.target === parts.trigger && parts.trigger.matches(":focus-visible")) openCard(parts, true);
    });
    document.addEventListener("focusout", function (event) {
      var parts = hoverCard(event.target);
      var into = hoverCard(event.relatedTarget);
      if (parts && !(into && into.card === parts.card)) closeCard(parts.card);
    });
    document.addEventListener("click", function (event) {
      var parts = hoverCard(event.target);
      if (parts && parts.trigger.contains(event.target)) {
        clearTimeout(hoverTimer);
        pinnedCard = parts.card;
      }
    });
    // The card shows right after this event, so the next frame places it, or with anchor positioning reads where the
    // browser placed it, before it paints: a card above its trigger then grows from its bottom edge.
    document.addEventListener(
      "beforetoggle",
      function (event) {
        var card = event.target;
        if (!(card instanceof Element) || !card.matches(".g-hovercard")) return;
        if (event.newState === "closed" && pinnedCard === card) pinnedCard = null;
        if (event.newState === "closed") card.removeAttribute("data-instant");
        if (event.newState === "open") {
          requestAnimationFrame(function () {
            if (!isOpen(card)) return;
            if (anchored) card.toggleAttribute("data-above", isAbove(card));
            else placeCard(card);
          });
        }
      },
      true
    );
    if (!anchored) {
      document.addEventListener("scroll", placeOpenCard, { capture: true, passive: true });
      window.addEventListener("resize", placeOpenCard);
    }
  }

  function onPage() {
    render();
    watchScrollers();
    watchMenu();
    watchToc();
    if (!navigator.clipboard) {
      document.querySelectorAll(".g-copy-page").forEach(function (button) {
        button.hidden = true;
      });
    }
    followMovedAnchor();
    initSearch();
    initChecklist();
  }

  document.addEventListener("click", function (event) {
    var target = event.target instanceof Element ? event.target : null;
    if (!target) return;
    if (target.closest("#burger-button")) placeMenu();
    if (target.closest(".g-footer-links__cookies")) manageCookies();
    if (target.closest(".g-copy-page")) copyPage();
    var vote = target.closest(".g-feedback__button");
    if (vote) sendFeedback(vote);
  });

  document.addEventListener("focusout", function (event) {
    var input = event.target;
    if (input instanceof HTMLInputElement && input.closest("#search-dialog") && input.value) {
      track("event", "search", { search_term: input.value });
    }
  });

  window.addEventListener("hashchange", followMovedAnchor);
  window.addEventListener("scroll", placeMenu, { passive: true });
  window.addEventListener("resize", placeMenu);

  initConsent();
  watchHoverCards();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", onPage);
  else onPage();
})();
