// Covers for /library, engraved in one colour by scripts/engrave.py or the cover
// picker (scripts/cover-picker.html). The shelf's come side by side in a few sheets
// (scripts/build_sheets.py). They stand on a shelf in the table's order, with
// the icons they have there: beside it on wide screens, and above it on small ones, in
// rows you swipe along, where the two scroll together. Opening a book puts its cover
// there, large, and kept in view; on small ones, until you scroll on.

(function () {
  "use strict";

  var tbody = document.querySelector(".tbl--books tbody"), side = document.querySelector(".js-covers");
  if (!tbody || !side) return;
  var shelf = side.querySelector(".covers__shelf"), front = side.querySelector(".covers__front"), what = side.querySelector(".covers__what");
  var wide = matchMedia("(min-width: 1100px)");

  var TALL = 120, GAP = 8;      // of the covers on the shelf
  var ink, paper, art = [];     // every canvas on the page, with its picture and where it is in it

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
    if (!it.img || !it.img.naturalWidth) return;
    c.width = it.w; c.height = it.h;     // also clears it
    g.drawImage(it.img, it.x, 0, it.w, it.h, 0, 0, it.w, it.h);
    g.globalCompositeOperation = "source-in";
    g.fillStyle = ink; g.fillRect(0, 0, c.width, c.height);
    g.globalCompositeOperation = "destination-over";
    g.fillStyle = paper; g.fillRect(0, 0, c.width, c.height);
    c.style.width = it.w * it.dot + "px";
    c.style.height = it.h * it.dot + "px";
  }

  // Whether dots of an engraving this fine are a whole number of this screen's pixels.
  function fits(tall, dots) { return tall * (window.devicePixelRatio || 1) % dots === 0; }

  // A canvas for a cover, which is as many dots tall as the shelf's.
  function cover(row, tall) {
    var box = row.dataset.cover.split("x").map(Number), k = fits(TALL, 240) ? 2 : 1;      // its size when 120 tall
    var it = { canvas: document.createElement("canvas"), img: null, x: 0, w: box[0] * k, h: box[1] * k, dot: tall / TALL / k };
    it.canvas.className = "cover";
    it.canvas.style.width = it.w * it.dot + "px";
    it.canvas.style.height = it.h * it.dot + "px";
    art.push(it);
    return it;
  }

  function start() {
    var rows = Array.prototype.slice.call(tbody.querySelectorAll(".xrow[data-cover]"));
    if (!rows.length) return;

    colours();

    rows.forEach(function (row) {
      var spot = document.createElement("div");
      spot.className = "spot";
      spot.title = row.dataset.title;
      row.small = cover(row, TALL);
      spot.append(row.small.canvas);
      // The same icons as in the table: reading or read, and the star.
      var icons = row.querySelectorAll("svg.mark");
      if (icons.length) {
        var tag = document.createElement("div");
        tag.className = "spot__marks";
        icons.forEach(function (icon) { tag.append(icon.cloneNode(true)); });
        spot.append(tag);
      }
      spot.addEventListener("pointerdown", function () { large(row); }, { passive: true });
      spot.addEventListener("click", function () { open(row); });
      spot.addEventListener("mouseenter", function () { row.classList.add("is-near"); });
      spot.addEventListener("mouseleave", function () { row.classList.remove("is-near"); });
      row.addEventListener("mouseenter", function () { spot.classList.add("is-near"); });
      row.addEventListener("mouseleave", function () { spot.classList.remove("is-near"); });
      row.spot = spot;
    });

    var next = 0, books = side.dataset.books.split(",");
    side.dataset[fits(TALL, 240) ? "medium" : "small"].split(" ").forEach(function (src, n) {
      var sheet = new Image(), x = 0, its = rows.slice(next, next += Number(books[n])).map(function (r) { return r.small; });
      its.forEach(function (it) { it.x = x; x += it.w; });
      sheet.onload = function () { its.forEach(function (it) { it.img = sheet; paint(it); }); };
      sheet.src = src;
    });

    // The large one, in the finest engraving that fits. Until it's here, the shelf's.
    function large(row) {
      var tall = wide.matches ? 480 : shelf.clientHeight >= 240 ? 240 : 120, all = row.big = row.big || {};
      if (all[tall]) return all[tall];
      var it = cover(row, tall), img = new Image(), dots = fits(tall, 480) ? 480 : fits(tall, 240) ? 240 : 120;
      it.img = row.small.img; it.x = row.small.x;
      paint(it);
      img.onload = function () {
        it.img = img; it.x = 0; it.w = img.naturalWidth; it.h = img.naturalHeight; it.dot = tall / dots;
        paint(it);
      };
      img.src = "/public/covers/" + row.dataset.slug + { 480: "", 240: "-medium", 120: "-small" }[dots] + ".png?v=" + row.dataset.art;
      return all[tall] = it.canvas;
    }

    // It's on its way as soon as you press, before you let go.
    tbody.addEventListener("pointerdown", function (e) {
      var row = e.target.closest(".xrow[data-cover]");
      if (row) large(row);
    }, { passive: true });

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
      pairs = null;
      go("page", true);
    }

    // ── Scrolling together ──
    // On small screens the shelf and the table show the same books: whichever you move
    // leads, and the other comes along. A script would hear of each step too late to keep
    // up with a finger, so the browser moves it, on the leader's own scroll timeline.
    // The table leads until you swipe the shelf, and again once the shelf comes to rest.

    var list = tbody.closest(".sec"), root = document.documentElement;
    var pairs = null;      // the same place in both, [page, shelf], from start to end
    var lead = "", moves = [], step = null, touch = null, held = false, rest = 0;

    // Rows and covers aren't all the same size, so where they'd line up is evened out
    // over the books around, or you'd see the speed change.
    function survey() {
      var t = tbody.getBoundingClientRect(), n = shown.length, k = Math.min(12, n - 1);
      var ends = [t.bottom + window.scrollY - root.clientHeight, Math.max.apply(null, Array.from(shelf.children, function (r) { return r.offsetWidth; })) - shelf.clientWidth];
      pairs = [];
      if (!n || ends[0] < 1 || ends[1] < 1) return;
      var left = shelf.firstChild.getBoundingClientRect().left, along = [];
      var off = shown.map(function (r, i) {
        var a = r.getBoundingClientRect(), b = r.spot.getBoundingClientRect();
        along.push((a.top + a.height / 2 - t.top) / t.height);
        return (b.left + b.width / 2 - left) / (ends[1] + shelf.clientWidth) - along[i];
      });
      for (var twice = 0; twice < 2; twice++) {
        off = off.map(function (_, i) {
          for (var sum = 0, j = i - k; j <= i + k; j++) sum += j < 0 ? -off[-j] : j < n ? off[j] : -off[2 * (n - 1) - j];
          return sum / (2 * k + 1);
        });
      }
      pairs.push([0, 0]);
      for (var i = 4; i < n - 4; i += 4) pairs.push([along[i] * ends[0], (along[i] + off[i]) * ends[1]]);
      pairs.push(ends);
    }

    // Where the other one is when this one (0 is the page, 1 the shelf) is here.
    function match(here, one) {
      var i = 1, end = pairs[pairs.length - 1][one];
      here = Math.max(0, Math.min(end, here));
      while (i < pairs.length - 1 && pairs[i][one] < here) i++;
      var a = pairs[i - 1], b = pairs[i], two = 1 - one;
      return a[two] + (b[two] - a[two]) * (here - a[one]) / (b[one] - a[one] || 1);
    }

    // Stops the one that was moved where it is, and makes that its own scroll position.
    function still() {
      var moved = moves.length && new DOMMatrix(getComputedStyle(lead === "page" ? shelf.firstChild : list).transform);
      moves.forEach(function (m) { m.cancel(); });
      if (moved && lead === "page") shelf.scrollLeft -= moved.e;
      if (moved && lead === "shelf") window.scrollTo(0, window.scrollY - moved.f);
      moves = []; step = null; lead = "";
    }

    function go(who, jump) {
      still();
      if (wide.matches || side.classList.contains("is-open")) return;
      if (!pairs) survey();
      if (!pairs.length) return;
      lead = who;
      var one = who === "page" ? 0 : 1, two = 1 - one, ends = pairs[pairs.length - 1];
      var here = one ? shelf.scrollLeft : window.scrollY, base = one ? window.scrollY : shelf.scrollLeft;
      var start = Math.max(0, Math.min(ends[one], here)), apart = jump ? 0 : base - match(here, one);
      var frames = pairs.map(function (p) { return [p[one], p[two]]; }).concat([[start, match(here, one)]])
        .sort(function (a, b) { return a[0] - b[0]; })
        .map(function (p) {
          // If they were apart, they close in on each other instead of jumping.
          var near = Math.max(0, 1 - Math.abs(p[0] - start) / 400), to = Math.max(0, Math.min(ends[two], p[1] + apart * near * near));
          return { offset: p[0] / ends[one], transform: one ? "translate3d(0," + (base - to) + "px,0)" : "translate3d(" + (base - to) + "px,0,0)" };
        });
      var how = { fill: "both", duration: 1000 };
      if (window.ScrollTimeline) {
        how = { fill: "both", rangeStart: "0px", rangeEnd: ends[one] + "px", timeline: new ScrollTimeline(one ? { source: shelf, axis: "inline" } : { source: root, axis: "block" }) };
      }
      moves = (one ? [list] : Array.from(shelf.children)).map(function (el) { return el.animate(frames, how); });
      if (window.ScrollTimeline) return;
      // Older browsers: the same, a step at a time.
      step = function () {
        var at = Math.max(0, Math.min(1, (one ? shelf.scrollLeft : window.scrollY) / ends[one]));
        moves.forEach(function (m) { m.currentTime = at * 1000; });
      };
      moves.forEach(function (m) { m.pause(); });
      step();
    }

    function settle() {
      clearTimeout(rest);
      rest = setTimeout(function () { if (lead === "shelf" && !held) go("page"); }, 150);
    }

    window.addEventListener("scroll", function () {
      if (lead === "page" && step) step();
      // Scrolling on from an open book puts it back on the shelf.
      if (from !== null && !wide.matches && Math.abs(window.scrollY - from) > 20) { away = true; show(); }
    }, { passive: true });
    shelf.addEventListener("scroll", function () {
      if (lead !== "shelf") return;
      if (step) step();
      settle();
    }, { passive: true });

    // A swipe across the covers moves them, and one up or down moves the page wherever it starts.
    window.addEventListener("touchstart", function (e) {
      held = shelf.contains(e.target);
      touch = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      if (held) still(); else if (lead === "shelf") go("page");
      from = side.classList.contains("is-open") ? window.scrollY : null;
    }, { passive: true });
    window.addEventListener("touchmove", function (e) {
      if (!held || !touch) return;
      var dx = Math.abs(e.touches[0].clientX - touch.x), dy = Math.abs(e.touches[0].clientY - touch.y);
      if (dx + dy < 3) return;
      go(dx > dy ? "shelf" : "page");
      touch = null;
    }, { passive: true });
    ["touchend", "touchcancel"].forEach(function (type) {
      window.addEventListener(type, function () {
        held = false;
        if (!lead) go("page"); else if (lead === "shelf") settle();
      }, { passive: true });
    });
    window.addEventListener("wheel", function (e) {
      var who = shelf.contains(e.target) && Math.abs(e.deltaX) > Math.abs(e.deltaY) ? "shelf" : "page";
      if (lead && who !== lead) go(who);
      if (from === null && side.classList.contains("is-open")) from = window.scrollY;
    }, { passive: true });
    window.addEventListener("keydown", function () { if (lead === "shelf") go("page"); });

    var away = false;      // the open book is back on the shelf
    var from = null;       // where you began to scroll from it

    function open(row) {
      var btn = row.querySelector(".xrow__toggle");
      row.classList.remove("is-near");
      if (away && row.classList.contains("is-open")) { away = false; show(); }
      else btn.click();
      if (matchMedia("(hover: hover)").matches) btn.focus({ preventScroll: true });      // so the arrow keys carry on from here
      row.scrollIntoView({ block: "nearest" });
    }

    function show() {
      var row = !away && tbody.querySelector(".xrow.is-open[data-cover]");
      still();
      from = pairs = null;
      side.classList.toggle("is-open", !!row);
      front.textContent = "";
      what.textContent = row ? row.dataset.title + " by " + row.dataset.author : many();
      if (!row) return go("page");
      front.append(large(row));
      // Close it, and the shelf is where the book stands.
      shelf.scrollLeft = row.spot.offsetLeft - (shelf.clientWidth - row.spot.offsetWidth) / 2;
    }

    front.addEventListener("click", function () {
      var row = tbody.querySelector(".xrow.is-open");
      if (row) open(row);
    });
    tbody.addEventListener("rowtoggle", function () { away = false; show(); });

    var count = 0;
    function refit() {
      if (lines() !== count) arrange();
      show();
    }
    arrange();
    wide.addEventListener("change", function () { away = false; refit(); });
    // Not every time a phone's toolbar comes and goes.
    var room = "";
    window.addEventListener("resize", function () {
      var now = root.clientWidth + " " + root.clientHeight;
      if (lines() !== count) refit();
      else if (now !== room && lead) { pairs = null; go(lead); }
      room = now;
    });

    new MutationObserver(function (list) {
      var moved = list.some(function (m) { return m.type === "childList" ? m.target === tbody : m.target.classList.contains("xrow"); });
      if (moved) { arrange(); show(); }
    }).observe(tbody, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });

    new MutationObserver(function () { colours(); art.forEach(paint); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    show();
  }

  start();
})();
