// Covers for /library, engraved in one colour by scripts/engrave.py or the cover
// picker (scripts/cover-picker.html). They stand on a shelf in the table's order, with
// the icons they have there: beside it on wide screens, and above it on small ones, in
// rows you swipe along, where the two scroll together. Opening a book puts its cover
// there, large, and kept in view.

(function () {
  "use strict";

  var tbody = document.querySelector(".tbl--books tbody"), side = document.querySelector(".js-covers");
  if (!tbody || !side) return;
  var shelf = side.querySelector(".covers__shelf"), front = side.querySelector(".covers__front"), what = side.querySelector(".covers__what");
  var wide = matchMedia("(min-width: 1100px)");

  var ENGRAVING = 2;      // raise it when every cover is engraved anew, so browsers fetch them again
  var TALL = 120, GAP = 8;      // of the covers on the shelf
  var ink, paper, art = [];     // every canvas on the page, with its picture

  function luma(rgb) {
    var v = rgb.match(/[\d.]+/g).map(Number);
    return v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11;
  }

  // Always dark on light, or a dark theme would show a negative.
  function colours() {
    var cs = getComputedStyle(document.body), a = cs.color, b = cs.backgroundColor, dark = luma(a) > luma(b);
    ink = dark ? b : a; paper = dark ? a : b;
  }

  function paint(it) {
    var c = it.canvas, g = c.getContext("2d");
    if (!it.img.naturalWidth) return;
    c.width = it.img.naturalWidth; c.height = it.img.naturalHeight;     // also clears it
    g.drawImage(it.img, 0, 0);
    g.globalCompositeOperation = "source-in";
    g.fillStyle = ink; g.fillRect(0, 0, c.width, c.height);
    g.globalCompositeOperation = "destination-over";
    g.fillStyle = paper; g.fillRect(0, 0, c.width, c.height);
    c.style.width = c.width * it.dot + "px";
    c.style.height = c.height * it.dot + "px";
  }

  // The finest engraving whose dots are a whole number of this screen's pixels.
  function size(tall) {
    var real = tall * (window.devicePixelRatio || 1);
    return [[480, ""], [240, "-medium"]].filter(function (s) { return real % s[0] === 0; }).concat([[120, "-small"]])[0];
  }

  // Shelved covers are fetched as they come near the part of the shelf you see.
  var near = null;
  function watch() {
    if (near) near.disconnect();
    near = new IntersectionObserver(function (list) {
      list.forEach(function (x) {
        if (!x.isIntersecting) return;
        near.unobserve(x.target);
        x.target.load();
      });
    }, wide.matches ? { rootMargin: "800px" } : { root: shelf, rootMargin: "1200px" });
    art.forEach(function (it) { if (!it.img.src) near.observe(it.canvas); });
  }

  function cover(row, id, tall, later) {
    var it = { canvas: document.createElement("canvas"), img: new Image() };
    var fit = size(tall), box = (row.dataset.cover || "80x120").split("x");      // its size when 120 tall
    it.dot = tall / fit[0];
    it.canvas.className = "cover";
    it.canvas.style.width = box[0] * tall / 120 + "px";
    it.canvas.style.height = box[1] * tall / 120 + "px";
    it.img.onload = function () { paint(it); };
    it.canvas.load = function () { it.img.src = "/public/covers/" + row.dataset.slug + fit[1] + ".png?v=" + ENGRAVING + "-" + id; };
    if (!later) it.canvas.load();
    art.push(it);
    return it.canvas;
  }

  function start(picks) {
    var rows = Array.prototype.slice.call(tbody.querySelectorAll(".xrow")).filter(function (r) { return picks[r.dataset.slug]; });
    if (!rows.length) return;

    colours();

    rows.forEach(function (row) {
      var spot = document.createElement("div");
      spot.className = "spot";
      spot.title = row.dataset.title;
      spot.append(cover(row, picks[row.dataset.slug], TALL, true));
      // The same icons as in the table: reading or read, and the star.
      var icons = row.querySelectorAll("svg.mark");
      if (icons.length) {
        var tag = document.createElement("div");
        tag.className = "spot__marks";
        icons.forEach(function (icon) { tag.append(icon.cloneNode(true)); });
        spot.append(tag);
      }
      spot.addEventListener("click", function () { open(row); });
      spot.addEventListener("mouseenter", function () { row.classList.add("is-near"); });
      spot.addEventListener("mouseleave", function () { row.classList.remove("is-near"); });
      row.addEventListener("mouseenter", function () { spot.classList.add("is-near"); });
      row.addEventListener("mouseleave", function () { spot.classList.remove("is-near"); });
      row.spot = spot;
    });

    // How many rows fit above the table. Beside it, the shelf wraps by itself.
    function lines() {
      return wide.matches ? 0 : Math.max(1, Math.floor((shelf.clientHeight + GAP) / (TALL + GAP)));
    }

    function many() {
      var n = rows.filter(function (r) { return !r.hidden; }).length;
      return n + (n === 1 ? " book" : " books");
    }

    // In the table's order, and only the ones it shows.
    var shown = [];
    function arrange() {
      shown = rows.filter(function (r) { return !r.hidden; }).sort(function (a, b) { return a.rowIndex - b.rowIndex; });
      what.textContent = many();
      count = lines();
      if (!count) shelf.replaceChildren.apply(shelf, shown.map(function (r) { return r.spot; }));
      else {
        // Each goes in the row that's shortest so far, so they end together.
        var parts = [], long = [];
        for (var i = 0; i < count; i++) {
          parts.push(document.createElement("div"));
          parts[i].className = "covers__row";
          long.push(0);
        }
        shown.forEach(function (r) {
          var k = long.indexOf(Math.min.apply(null, long));
          parts[k].append(r.spot);
          long[k] += parseFloat(r.spot.firstChild.style.width) + GAP;
        });
        shelf.replaceChildren.apply(shelf, parts);
      }
      shelf.scrollLeft = slip = 0;
      marks = null;
      follow("page");
      watch();
    }

    // ── Scrolling together ──
    // On small screens the shelf and the table show the same books: whichever you move
    // leads, and the other follows. Both start and end together, and in between they
    // line up every dozen books, as rows and covers aren't all the same size.

    var marks = null;      // how far along the table and the shelf those books are, from 0 to 1
    var lead = "page", touch = null, slip = 0, start = 0;

    function survey() {
      var t = tbody.getBoundingClientRect(), left = shelf.getBoundingClientRect().left - shelf.scrollLeft;
      marks = [[0, 0]];
      for (var i = 12; i < shown.length - 6; i += 12) {
        marks.push([(shown[i].getBoundingClientRect().top - t.top) / t.height, (shown[i].spot.getBoundingClientRect().left - left) / shelf.scrollWidth]);
      }
      marks.push([1, 1]);
    }

    // From one to the other: 0 is the table, 1 the shelf.
    function match(at, from) {
      var i = 1;
      at = Math.max(0, Math.min(1, at));
      while (i < marks.length - 1 && marks[i][from] < at) i++;
      var a = marks[i - 1], b = marks[i], to = 1 - from;
      return a[to] + (b[to] - a[to]) * (at - a[from]) / (b[from] - a[from] || 1);
    }

    // How far the page scrolls until the table's end is in view, and the shelf until its own.
    function pageEnd() { return tbody.getBoundingClientRect().bottom + window.scrollY - document.documentElement.clientHeight; }
    function shelfEnd() { return shelf.scrollWidth - shelf.clientWidth; }

    // Where the one that follows should be.
    function target(who) {
      if (wide.matches || side.classList.contains("is-open") || pageEnd() < 1 || shelfEnd() < 1) return null;
      if (!marks) survey();
      return who === "page" ? match(window.scrollY / pageEnd(), 0) * shelfEnd() : match(shelf.scrollLeft / shelfEnd(), 1) * pageEnd();
    }

    function follow(who) {
      var to = target(who);
      if (to === null) return;
      // If they were apart, they close in on each other instead of jumping.
      to += slip * Math.max(0, 1 - Math.abs((who === "page" ? window.scrollY : shelf.scrollLeft) - start) / 300);
      if (who === "page") shelf.scrollLeft = to; else window.scrollTo(0, to);
    }

    function take(who) {
      var to = target(who);
      lead = who;
      start = who === "page" ? window.scrollY : shelf.scrollLeft;
      slip = to === null ? 0 : (who === "page" ? shelf.scrollLeft : window.scrollY) - to;
    }

    window.addEventListener("scroll", function () { if (lead === "page") follow("page"); }, { passive: true });
    shelf.addEventListener("scroll", function () { if (lead === "shelf") follow("shelf"); }, { passive: true });

    // A swipe across the covers moves them, and one up or down moves the page wherever it starts.
    window.addEventListener("touchstart", function (e) {
      touch = { x: e.touches[0].clientX, y: e.touches[0].clientY, shelf: shelf.contains(e.target) };
    }, { passive: true });
    window.addEventListener("touchmove", function (e) {
      if (!touch) return;
      var dx = Math.abs(e.touches[0].clientX - touch.x), dy = Math.abs(e.touches[0].clientY - touch.y);
      if (dx + dy < 3) return;
      take(touch.shelf && dx > dy ? "shelf" : "page");
      touch = null;
    }, { passive: true });
    window.addEventListener("wheel", function (e) {
      var who = shelf.contains(e.target) && Math.abs(e.deltaX) > Math.abs(e.deltaY) ? "shelf" : "page";
      if (who !== lead) take(who);
    }, { passive: true });
    window.addEventListener("keydown", function () { if (lead !== "page") take("page"); });

    function open(row) {
      var btn = row.querySelector(".xrow__toggle");
      row.classList.remove("is-near");
      btn.click();
      if (matchMedia("(hover: hover)").matches) btn.focus({ preventScroll: true });      // so the arrow keys carry on from here
      row.scrollIntoView({ block: "nearest" });
    }

    function show() {
      var row = tbody.querySelector(".xrow.is-open"), id = row && picks[row.dataset.slug];
      side.classList.toggle("is-open", !!id);
      front.textContent = "";
      what.textContent = id ? row.dataset.title + " by " + row.dataset.author : many();
      marks = null;
      if (!id) return;
      var tall = wide.matches ? 480 : shelf.clientHeight >= 240 ? 240 : 120;
      row.big = row.big || {};
      front.append(row.big[tall] = row.big[tall] || cover(row, id, tall));
      // Close it, and the shelf is where the book stands.
      lead = "";
      shelf.scrollLeft = row.spot.offsetLeft - (shelf.clientWidth - row.spot.offsetWidth) / 2;
    }

    front.addEventListener("click", function () {
      var row = tbody.querySelector(".xrow.is-open");
      if (row) open(row);
    });
    tbody.addEventListener("rowtoggle", show);

    var count = 0;
    function refit() {
      if (lines() !== count) arrange();
      show();
    }
    arrange();
    wide.addEventListener("change", refit);
    window.addEventListener("resize", function () {
      marks = null;
      if (lines() !== count) refit();
    });

    new MutationObserver(function (list) {
      var moved = list.some(function (m) { return m.type === "childList" ? m.target === tbody : m.target.classList.contains("xrow"); });
      if (moved) { arrange(); show(); }
    }).observe(tbody, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });

    new MutationObserver(function () { colours(); art.forEach(paint); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    show();
  }

  fetch("/data/covers.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(start)
    .catch(function () {});      // the page works without them
})();
