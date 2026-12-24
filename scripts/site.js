(function () {
  "use strict";

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var root = document.documentElement;
  var EMAIL = "tomas@palmeirim.com";
  var PAGES = ["/", "/work", "/library", "/travels", "/contact"];

  function fold(s) {
    return String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/’/g, "'");
  }

  // ── Themes ──
  // A random theme per visit, kept while you browse (and shared with any page
  // reading the "theme" key). Each page picks it before it shows anything (page() in
  // build_site.py, with this list). T, or the button in the top bar, moves to the next
  // one; Shift+T goes back.

  var THEMES = [
    "light", "dark", "nocturne", "dawn", "moss", "glacial", "ember", "midnight", "fog", "alabaster",
    "obsidian", "oxide", "parchment", "slate", "bone", "carbon", "verdant", "porcelain", "terra", "caspian",
    "wool", "laurel", "umber", "onyx", "marine", "ivory", "copper", "arctic", "bruise", "kiln",
    "brine", "blueprint", "amber", "mint", "ocean", "phosphor", "plasma", "crt", "lcd", "nixie",
    "vectrex", "commodore", "gameboy", "hypercard", "minitel", "xerox", "dotmatrix", "patriot", "azulejo", "bauhaus",
    "tiffany", "noir", "rothko", "mainframe", "workbench", "vt220", "spectrum", "scope", "nextstep", "hpcalc",
    "indigo", "trs80", "radar", "atarist", "lisa", "fairlight", "sharp", "tektronix", "thomson", "plato",
    "bbcmicro", "kaypro", "wang", "amstrad", "coco", "osborne", "adm3a", "sparc", "ti99", "apollo",
    "olivetti", "heathkit", "hal", "nostromo", "tron", "matrix", "lcars", "blade", "wargames", "alien",
    "robocop", "neuromancer", "deathstar", "predator", "oblivion", "fallout", "akira", "cowboy", "jarvis",
    "westworld", "shodan"
  ];

  var theme = "light";

  var themeStore = (function () {
    try { sessionStorage.setItem("__t", "1"); sessionStorage.removeItem("__t"); return sessionStorage; } catch (_e) {}
    try { localStorage.setItem("__t", "1"); localStorage.removeItem("__t"); return localStorage; } catch (_e) {}
    return null;
  })();

  function applyTheme(name) {
    if (THEMES.indexOf(name) === -1) name = "light";
    THEMES.forEach(function (t) { root.classList.remove(t); });
    if (name !== "light") root.classList.add(name);
    favicon();
    return name;
  }

  function setTheme(name) {
    theme = applyTheme(name);
    try { if (themeStore) themeStore.setItem("theme", theme); } catch (_e) {}
    var btn = $(".js-theme");
    if (!btn) return;
    btn.title = "Theme: " + theme;
    btn.setAttribute("aria-label", "Theme: " + theme + ". Next theme");
  }

  // The palm from the family crest, in the theme's colours. Also in public/favicon.svg.
  var PALM = "M3 1h3v1h-3zM10 1h3v1h-3zM2 2h5v1h-5zM9 2h5v1h-5zM1 3h2v1h-2zM5 3h2v1h-2zM8 3h3v1h-3zM13 3h2v1h-2zM1 4h1v1h-1zM6 4h5v1h-5zM14 4h1v1h-1zM4 5h8v1h-8zM2 6h3v1h-3zM7 6h2v1h-2zM11 6h3v1h-3zM1 7h2v1h-2zM6 7h3v1h-3zM13 7h2v1h-2zM1 8h1v1h-1zM5 8h2v1h-2zM8 8h2v1h-2zM14 8h1v1h-1zM5 9h1v1h-1zM8 9h2v1h-2zM8 10h2v1h-2zM7 11h2v1h-2zM7 12h2v1h-2zM6 13h4v1h-4zM3 14h10v1h-10z";

  function favicon() {
    var cs = getComputedStyle(root);
    var bg = cs.getPropertyValue("--bg").trim(), fg = cs.getPropertyValue("--text").trim();
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges">' +
      '<path fill="' + bg + '" d="M0 0h16v16H0z"/>' +
      '<path fill="' + fg + '" d="' + PALM + '"/></svg>';
    var link = $('link[rel="icon"]');
    if (link) link.href = "data:image/svg+xml," + encodeURIComponent(svg);
  }

  function cycleTheme(delta) {
    var i = (THEMES.indexOf(theme) + delta + THEMES.length) % THEMES.length;
    setTheme(THEMES[i]);
  }

  // ── Tables: rows that open into a full-width block ──
  // One open per table. An open row's slug goes in the URL (#the-trial), so the
  // address bar always holds a link to what you're looking at.

  function toggleRow(row, open, quiet) {
    var btn = $(".xrow__toggle", row), note = row.nextElementSibling;
    if (open === undefined) open = btn.getAttribute("aria-expanded") !== "true";
    btn.setAttribute("aria-expanded", String(open));
    if (open) fitNote(note);
    note.hidden = !open || !note.textContent;   // some places have no note
    row.classList.toggle("is-open", open);
    if (!quiet) setHash(open ? row.dataset.slug : "");
    // /travels turns its globe to the open row.
    row.dispatchEvent(new CustomEvent("rowtoggle", { bubbles: true, detail: { open: open } }));
  }

  function setHash(slug) {
    var url = location.pathname + location.search + (slug ? "#" + slug : "");
    history.replaceState(null, "", url);
  }

  // A note spans exactly the visible columns. Spanning a column that small
  // screens hide would conjure a phantom column and shift the others.
  function fitNote(note) {
    var heads = $$("thead th", note.closest("table"));
    note.firstElementChild.colSpan = heads.filter(function (th) { return th.offsetParent !== null; }).length || heads.length;
  }

  window.addEventListener("resize", function () {
    $$(".xrow.is-open + .note").forEach(fitNote);
  });

  function closeRows(tbody, quiet) {
    $$(".xrow.is-open", tbody).forEach(function (r) { toggleRow(r, false, quiet); });
  }

  $$(".js-xtable").forEach(function (tbody) {
    // Quick repeat clicks shouldn't select text over the open block.
    tbody.addEventListener("mousedown", function (e) {
      if (e.detail > 1 && e.target.closest(".xrow")) e.preventDefault();
    });

    tbody.addEventListener("click", function (e) {
      if (e.target.closest(".note a")) return;
      var row = e.target.closest(".xrow");
      if (!row) return;
      var wasOpen = row.classList.contains("is-open");
      closeRows(tbody, true);
      toggleRow(row, !wasOpen);
    });
  });

  // Open the row named in the URL, e.g. /library#the-trial.
  function openFromHash() {
    var slug = decodeURIComponent(location.hash.slice(1));
    if (!slug) return;
    var row = $('.xrow[data-slug="' + slug.replace(/"/g, "") + '"]');
    if (!row) return;
    closeRows(row.parentNode, true);
    toggleRow(row, true, true);
    row.scrollIntoView({ block: "center" });
  }

  window.addEventListener("hashchange", openFromHash);

  // Coming back with the back button restores the old page from memory;
  // start it fresh instead, with nothing left open.
  window.addEventListener("pageshow", function (e) {
    if (!e.persisted) return;
    $$(".js-xtable").forEach(function (tbody) { closeRows(tbody, true); });
    setHash("");
  });

  // ── Library and Travels: sort ──

  var sortable = $(".js-sortable");
  var lastName = function (a) { var p = a.split(" "); return p[p.length - 1]; };
  var bare = function (t) { return t.replace(/^The /, ""); };

  var SORTS = {
    shelf: function (a, b) { return a.dataset.i - b.dataset.i; },
    year: function (a, b) { return (a.dataset.year || 9999) - (b.dataset.year || 9999); },     // unknown ones go last
    title: function (a, b) { return bare(a.dataset.title).localeCompare(bare(b.dataset.title)); },
    author: function (a, b) { return lastName(a.dataset.author).localeCompare(lastName(b.dataset.author)); },
    name: function (a, b) { return a.dataset.name.localeCompare(b.dataset.name); },
    continent: function (a, b) {
      return a.dataset.continent.localeCompare(b.dataset.continent) || a.dataset.name.localeCompare(b.dataset.name);
    }
  };

  $$(".sort [data-sort]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      $$(".sort [data-sort]").forEach(function (b) { b.setAttribute("aria-checked", String(b === btn)); });
      $$(".xrow", sortable).sort(SORTS[btn.dataset.sort]).forEach(function (row) {
        var note = row.nextElementSibling;
        sortable.appendChild(row);
        sortable.appendChild(note);
      });
    });
  });

  // ── Filter ──
  // / shows a filter line above the table; typing narrows the rows, Esc clears.
  // The library can also show only the books I've read.

  var filter = $(".js-filter");
  var filterInput = filter && $(".filter__input", filter);
  var filterTable = filter && $(".js-xtable", filter.parentNode), only = "";

  function applyFilter() {
    var q = fold(filterInput.value.trim()), shown = 0;
    $$(".xrow", filterTable).forEach(function (row) {
      var note = row.nextElementSibling;
      var hit = (!only || only in row.dataset) && (!q || fold(row.textContent + " " + note.textContent).indexOf(q) !== -1);
      if (!hit && row.classList.contains("is-open")) toggleRow(row, false);
      row.hidden = !hit;
      if (hit) shown += 1;
    });
    $(".js-empty", filter.parentNode).hidden = shown > 0;
  }

  $$(".sort [data-show]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      $$(".sort [data-show]").forEach(function (b) { b.setAttribute("aria-checked", String(b === btn)); });
      only = btn.dataset.show;
      applyFilter();
    });
  });

  function openFilter() {
    if (!filter) return false;
    filter.hidden = false;
    filterInput.focus();
    filterInput.select();
    return true;
  }

  function closeFilter() {
    filterInput.value = "";
    applyFilter();
    filter.hidden = true;
  }

  if (filter) {
    filterInput.addEventListener("input", applyFilter);
    filterInput.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); closeFilter(); }
      else if (e.key === "ArrowDown" || e.key === "Enter") {
        var first = $(".xrow:not([hidden])", filterTable);
        if (first) { e.preventDefault(); focusRow(first); }
      }
    });
  }

  // ── Copy email ──

  var copy = $(".js-copy");
  if (copy) {
    copy.addEventListener("click", function () {
      var label = $(".js-copy-label");
      if (!navigator.clipboard) { location.href = "mailto:" + EMAIL; return; }
      navigator.clipboard.writeText(EMAIL).then(function () {
        label.textContent = "Copied " + EMAIL;
        setTimeout(function () { label.textContent = "Copy my email address"; }, 1800);
      });
    });
  }

  // ── Keyboard ──
  // 1–5 pages · arrows (or j/k) move through a table · Enter opens · Esc closes
  // / filter · T next theme (Shift+T previous)

  $$(".js-theme").forEach(function (b) { b.addEventListener("click", function () { cycleTheme(1); }); });

  function focusRow(tr) {
    $(".xrow__toggle", tr).focus({ preventScroll: true });
    tr.scrollIntoView({ block: "nearest" });
  }

  // Move to the next or previous visible row, starting in the page's table.
  function moveRow(delta) {
    var active = document.activeElement && document.activeElement.closest && document.activeElement.closest("tr.xrow");
    var tbody = active ? active.parentNode : $(".js-xtable");
    if (!tbody) return false;

    var rows = $$(".xrow:not([hidden])", tbody);
    var i = active ? rows.indexOf(active) + delta : (delta > 0 ? 0 : rows.length - 1);
    var next = rows[Math.max(0, Math.min(rows.length - 1, i))];
    if (!next) return false;

    // While a row is open, moving opens the next one, so you can read through them.
    if ($(".xrow.is-open", tbody) && !next.classList.contains("is-open")) {
      closeRows(tbody, true);
      toggleRow(next, true);
    }
    focusRow(next);
    return true;
  }

  document.addEventListener("keydown", function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;

    if (e.target.matches && e.target.matches("input, textarea, select")) return;

    var k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    var handled = true;

    if (k >= "1" && k <= "5") location.href = PAGES[+k - 1];
    else if (k === "t") cycleTheme(e.shiftKey ? -1 : 1);
    else if (k === "/") handled = openFilter();
    // Arrows (or j/k) move through the page's table; with no table they scroll as usual.
    else if (k === "ArrowDown" || k === "j") handled = moveRow(1);
    else if (k === "ArrowUp" || k === "k") handled = moveRow(-1);
    else if (k === "Escape" && $(".xrow.is-open")) {
      var open = $(".xrow.is-open");
      closeRows(open.parentNode);
      focusRow(open);
    }
    else if (k === "Escape" && filter && !filter.hidden) closeFilter();
    else handled = false;

    if (handled) e.preventDefault();
  });

  // ── Start ──

  setTheme(root.className || "light");
  openFromHash();

  // A page you come back to, or one the browser made ready, may have missed a new theme.
  function catchUp() {
    var now = null;
    try { now = themeStore && themeStore.getItem("theme"); } catch (_e) {}
    if (now && now !== theme) setTheme(now);
  }
  window.addEventListener("pageshow", function (e) { if (e.persisted) catchUp(); });
  document.addEventListener("prerenderingchange", catchUp);

  // ── The other pages, ready ──
  // Once this one is done, the others are fetched with what they show first, so
  // moving between them doesn't wait for the network. Browsers keep them for two
  // minutes (_headers), so after that they're fetched again when you're back at it.

  function get(url, how) { return fetch(url, Object.assign({ priority: "low" }, how)); }

  function fetchPages(after) {
    var last = 0;
    try { last = Number(sessionStorage.getItem("fetched")); } catch (_e) { return; }
    if (Date.now() - last < after || document.prerendering || (navigator.connection || {}).saveData) return;
    sessionStorage.setItem("fetched", Date.now());
    PAGES.filter(function (href) { return href !== location.pathname; }).forEach(function (href) {
      get(href, { cache: "no-cache" }).then(function (r) { return r.text(); }).then(function (text) {
        $$('script[src], link[rel="preload"]', new DOMParser().parseFromString(text, "text/html")).forEach(function (el) {
          if (!el.media || matchMedia(el.media).matches) get(el.getAttribute("src") || el.getAttribute("href")).catch(function () {});
        });
      }).catch(function () {});
    });
  }

  function whenDone() { setTimeout(fetchPages, 300, 60000); }
  if (document.readyState === "complete") whenDone(); else window.addEventListener("load", whenDone);
  ["touchstart", "pointermove", "keydown"].forEach(function (type) {
    window.addEventListener(type, function () { fetchPages(100000); }, { passive: true });
  });
})();
