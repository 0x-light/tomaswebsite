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
      spot.addEventListener("mouseenter", function () { row.classList.add("is-near"); });
      spot.addEventListener("mouseleave", function () { row.classList.remove("is-near"); });
      row.addEventListener("mouseenter", function () { spot.classList.add("is-near"); });
      row.addEventListener("mouseleave", function () { spot.classList.remove("is-near"); });
      row.spot = spot;
      spot.row = row;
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
      var img = new Image(), dots = fits(tall, 480) ? 480 : fits(tall, 240) ? 240 : 120, it = null;
      function finer() { it.img = img; it.x = 0; it.w = img.naturalWidth; it.h = img.naturalHeight; it.dot = tall / dots; }
      img.onload = function () { if (it) { finer(); paint(it); } };
      img.src = "/public/covers/" + row.dataset.slug + { 480: "", 240: "-medium", 120: "-small" }[dots] + ".png?v=" + row.dataset.art;
      return all[tall] = function () {
        if (it) return it.canvas;
        it = cover(row, tall);
        if (img.complete && img.naturalWidth) finer(); else { it.img = row.small.img; it.x = row.small.x; }
        paint(it);
        return it.canvas;
      };
    }

    // It's on its way as soon as you press, before you let go.
    // The shelf listens for all its covers: phones look every listener up again as it moves.
    tbody.addEventListener("pointerdown", function (e) {
      var row = e.target.closest(".xrow[data-cover]");
      if (row) large(row);
    }, { passive: true });
    shelf.addEventListener("pointerdown", function (e) {
      var spot = e.target.closest(".spot");
      if (spot) large(spot.row);
    }, { passive: true });
    shelf.addEventListener("click", function (e) {
      var spot = e.target.closest(".spot");
      if (spot) open(spot.row);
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
      renew();
      count = lines();
      level();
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
      follow(true);
    }

    // ── Scrolling together ──
    // On small screens the shelf and the table show the same books, and there's one
    // position for both: the page's. As the page scrolls, the browser slides the covers
    // along on its scroll timeline (a script would hear of each step too late to keep up).
    // A swipe across the covers is followed here instead, and moves them and the page in
    // the same frame.

    var root = document.documentElement;
    var pairs = null;               // the same place in both, [page, shelf], from start to end
    var bend = { from: 0, by: 0 };  // how far apart they were when one set off, and where
    var at = 0, far = 0;            // how far along the shelf is, and can go
    var line = window.ScrollTimeline && new ScrollTimeline({ source: root, axis: "block" });
    var moves = [];                 // the covers', while they follow the page
    var made = 0;                   // how far the page could go when they were made
    var last = 0, touched = false;  // when the page last moved, and whether a finger's on it
    var quiet = 0, anew = false;    // what's left for when it rests
    var swipe = null, frame = 0, rest = 0;

    // The height of the screen without a phone's toolbar, which comes and goes.
    var full = document.createElement("div"), tall = 0, across = 0;
    full.style.cssText = "position:fixed;top:0;width:0;height:100vh;height:100lvh;visibility:hidden;pointer-events:none";
    document.body.append(full);

    // Whether the screen got wider, narrower or taller than it's been.
    function resized() {
      var was = across + " " + tall;
      if (root.clientWidth !== across) { across = root.clientWidth; tall = low = 0; }
      tall = Math.max(tall, full.offsetHeight, window.innerHeight);
      return was !== across + " " + tall;
    }

    function reach() {
      return Math.max(0, Math.max.apply(null, Array.from(shelf.children, function (r) { return r.offsetWidth; })) - shelf.clientWidth);
    }

    // Rows and covers aren't all the same size, so where they'd line up is evened out
    // over the books around, or you'd see the speed change.
    function survey() {
      resized();
      level();
      var t = tbody.getBoundingClientRect(), n = shown.length, k = Math.min(12, n - 1);
      var deep = t.bottom + window.scrollY - tall;
      far = reach();
      pairs = [];
      if (!n || deep < 1 || far < 1) return;
      var left = shelf.firstChild.getBoundingClientRect().left, along = [];
      var off = shown.map(function (r, i) {
        var a = r.getBoundingClientRect(), b = r.spot.getBoundingClientRect();
        along.push((a.top + a.height / 2 - t.top) / t.height);
        return (b.left + b.width / 2 - left) / (far + shelf.clientWidth) - along[i];
      });
      for (var twice = 0; twice < 2; twice++) {
        off = off.map(function (_, i) {
          for (var sum = 0, j = i - k; j <= i + k; j++) sum += j < 0 ? -off[-j] : j < n ? off[j] : -off[2 * (n - 1) - j];
          return sum / (2 * k + 1);
        });
      }
      pairs.push([0, 0]);
      for (var i = 4; i < n - 4; i += 4) pairs.push([along[i] * deep, (along[i] + off[i]) * far]);
      pairs.push([deep, far]);
    }

    // Where the other one is when this one (0 is the page, 1 the shelf) is here. If they
    // were apart when it set off, they close in on each other instead of jumping.
    function match(here, one) {
      var i = 1, two = 1 - one, end = pairs[pairs.length - 1];
      here = Math.max(0, Math.min(end[one], here));
      while (i < pairs.length - 1 && pairs[i][one] < here) i++;
      var a = pairs[i - 1], b = pairs[i], near = Math.max(0, 1 - Math.abs(here - bend.from) / 400);
      var there = a[two] + (b[two] - a[two]) * (here - a[one]) / (b[one] - a[one] || 1) + bend.by * near * near;
      return Math.max(0, Math.min(end[two], there));
    }

    function setOff(one, here, there) {
      bend = { from: here, by: 0 };
      bend.by = there - match(here, one);
    }

    // A whole number of the screen's pixels, so the covers stay crisp.
    function whole(x) { var dots = window.devicePixelRatio || 1; return Math.round(x * dots) / dots; }

    function place(x) {
      at = x;
      Array.from(shelf.children).forEach(function (r) { r.style.transform = "translate3d(" + -whole(x) + "px,0,0)"; });
    }

    // Stops the covers where they are.
    function hold() {
      cancelAnimationFrame(frame);
      frame = 0;
      if (!moves.length) return;
      place(match(window.scrollY, 0));
      drop();
    }
    function drop() {
      moves.forEach(function (m) { m.cancel(); });
      moves = [];
    }

    // What's on the page has changed, so where they line up has too.
    function renew() { hold(); pairs = null; }

    // The covers go along with the page: from where they are, or straight to its place.
    function follow(jump) {
      cancelAnimationFrame(frame);
      frame = 0;
      clearTimeout(rest);
      rest = 0;
      if (wide.matches || side.classList.contains("is-open")) return hold();
      if (moves.length) at = match(window.scrollY, 0);
      if (!pairs || anew) survey();
      anew = false;
      if (!pairs.length) { drop(); return place(Math.max(0, Math.min(far, at))); }
      var here = window.scrollY;
      bend = { from: 0, by: 0 };
      if (!jump) setOff(0, here, at);
      place(match(here, 0));
      slide();
    }

    // iOS slides the covers itself, by how far the page has gone out of how far it can go. When
    // that changes, as a phone's toolbar folds away, iOS and the page no longer agree on where
    // the covers are, and they jump back and forth between the two. So the page gets as much
    // longer as the screen does, and how far it can go stays the same.
    var ios = window.CSS && CSS.supports("-webkit-touch-callout", "none");
    var foot = document.createElement("div"), low = 0, more = 0;
    document.body.append(foot);
    function level() {
      var high = window.innerHeight, was = more;
      if (!low || high < low || high > low + 200) low = high;      // any more than that isn't a toolbar
      more = ios && count ? high - low : 0;
      if (more === was) return;
      foot.style.height = more + "px";
      way();      // reading it makes it so now, before the covers are next placed
    }
    function way() { return root.scrollHeight - window.innerHeight; }

    function slide() {
      if (!line) return;
      made = way();
      var old = moves, deep = pairs[pairs.length - 1][0], here = bend.from;
      var stops = pairs.map(function (p) { return p[0]; });
      if (bend.by) for (var y = here - 400; y <= here + 400; y += 50) if (y > 0 && y < deep) stops.push(y);
      var frames = stops.sort(function (a, b) { return a - b; }).map(function (y) {
        return { offset: y / deep, transform: "translate3d(" + -match(y, 0) + "px,0,0)" };
      });
      moves = Array.from(shelf.children).map(function (el) {
        return el.animate(frames, { fill: "both", rangeStart: "0px", rangeEnd: deep + "px", timeline: line });
      });
      old.forEach(function (m) { m.cancel(); });
    }

    // If it changes all the same, they're made again, once the page rests: iOS starts new
    // ones from where the page was a frame ago, and it would show.
    function refresh() {
      function again() {
        if (!touched && !swipe && !frame && !rest && (anew || moves.length && made !== way())) follow();
      }
      level();
      clearTimeout(quiet);
      if (performance.now() - last > 150) again(); else quiet = setTimeout(again, 150);
    }
    ["touchstart", "touchend", "touchcancel"].forEach(function (type) {
      window.addEventListener(type, function (e) {
        touched = e.touches.length > 0;
        if (!touched) { last = performance.now(); refresh(); }
      }, { passive: true });
    });
    if (window.visualViewport) window.visualViewport.addEventListener("resize", refresh);

    // The shelf goes here, and the page with it. Past its ends, only the shelf does.
    function lead(x) {
      place(x);
      if (pairs.length) window.scrollTo({ top: match(x, 1), behavior: "instant" });
    }

    function setOut() {
      hold();
      clearTimeout(rest);
      rest = 0;
      if (!pairs) survey();
      if (pairs.length) setOff(1, at, window.scrollY);
    }

    // Past its ends the shelf gives less and less, as everything does on a phone, and
    // this is how far it gives for a finger that's this far past, and the other way round.
    function give(d) { var w = shelf.clientWidth; return w - w / (d * 0.55 / w + 1); }
    function pull(d) { var w = shelf.clientWidth; return w * d / (0.55 * (w - d)); }
    function past(x, how) { return x < 0 ? -how(-x) : x > far ? far + how(x - far) : x; }

    // Let go at this speed, in pixels a millisecond, it slows down as the page itself does
    // on a phone, and springs back from past its ends.
    function glide(speed, since) {
      var from = at, edge = null, off = 0, SLOW = Math.log(0.998), SPRING = 0.0109;
      function turn(end, now) { edge = end; off = from < 0 || from > far ? from - end : 0; from = null; since = now; }
      if (from < 0 || from > far) turn(from < 0 ? 0 : far, since);
      // Browsers call a little early or late, and it would show. This keeps an even pace.
      var last = 0, clock = 0, pace = 0;
      function even(now) {
        var gap = now - last;
        if (last) pace = pace ? pace + (Math.min(gap, pace * 1.5) - pace) * 0.1 : gap;
        last = now;
        clock += pace;
        clock = Math.abs(now - clock) > pace * 0.8 ? now : clock + (now - clock) * 0.1;
        return clock;
      }
      function step(now) {
        now = even(now);
        var t = Math.max(0, now - since), x;
        if (from !== null) {
          var left = Math.exp(SLOW * t);
          x = from + speed * (left - 1) / SLOW;
          if (x < 0 || x > far) {
            // Exactly when it got to the end, and how fast it was going.
            var end = x < 0 ? 0 : far;
            left = 1 + (end - from) * SLOW / speed;
            turn(end, since + Math.log(left) / SLOW);
            speed = Math.max(-4, Math.min(4, speed * left));      // or it'd spring too far
            t = Math.max(0, now - since);
          } else if (Math.abs(speed * left) < 0.01) return follow();
        }
        if (from === null) {
          x = edge + (off + (speed + SPRING * off) * t) * Math.exp(-SPRING * t);
          if (t > 100 && Math.abs(x - edge) < 0.3) { lead(edge); return follow(); }
        }
        lead(x);
        frame = requestAnimationFrame(step);
      }
      frame = requestAnimationFrame(step);
    }

    // A swipe across the covers moves them, and one up or down moves the page wherever it starts.
    window.addEventListener("touchstart", function (e) {
      var gliding = frame > 0, t = e.touches[0];
      from = side.classList.contains("is-open") ? window.scrollY : null;
      if (wide.matches || from !== null) return;
      swipe = null;
      if (gliding) hold();
      if (shelf.contains(e.target) && e.touches.length === 1) swipe = { x: t.clientX, y: t.clientY, start: null, trail: [], caught: gliding };
      else if (!moves.length) follow();
    }, { passive: true });
    shelf.addEventListener("touchmove", function (e) {
      if (!swipe) return;
      var t = e.touches[0], dx = Math.abs(t.clientX - swipe.x), dy = Math.abs(t.clientY - swipe.y);
      if (swipe.start === null) {
        if (dx + dy < 3) return;
        if (dx <= dy) { swipe = null; if (!moves.length) follow(); return; }
        setOut();
        swipe.start = past(at, pull);
        swipe.x = t.clientX;
      }
      if (e.cancelable) e.preventDefault();      // the page doesn't drift up or down meanwhile
      swipe.trail.push([e.timeStamp, t.clientX]);
      swipe.to = past(swipe.start + swipe.x - t.clientX, give);
      if (!frame) frame = requestAnimationFrame(function () { frame = 0; if (swipe) lead(swipe.to); });
    }, { passive: false });
    ["touchend", "touchcancel"].forEach(function (type) {
      shelf.addEventListener(type, function (e) {
        var was = swipe;
        swipe = null;
        if (!was) return;
        if (was.start === null) {
          // Touching it as it glides stops it, and doesn't open a book.
          if (was.caught && e.cancelable) e.preventDefault();
          if (!moves.length) follow();
          return;
        }
        cancelAnimationFrame(frame);
        lead(was.to);
        // As fast as the finger went at the end, unless it had stopped.
        var trail = was.trail.filter(function (p) { return e.timeStamp - p[0] < 100; }), a = trail[0], b = trail[trail.length - 1];
        var speed = a && e.timeStamp - b[0] < 50 ? (a[1] - b[1]) / Math.max(8, b[0] - a[0]) : 0;
        glide(Math.max(-8, Math.min(8, speed)), e.timeStamp);
      }, { passive: false });
    });

    // The same with a trackpad, in a small window.
    shelf.addEventListener("wheel", function (e) {
      if (wide.matches || Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
      e.preventDefault();
      if (moves.length || !rest) setOut();
      lead(Math.max(0, Math.min(far, at + e.deltaX)));
      clearTimeout(rest);
      rest = setTimeout(function () { rest = 0; follow(); }, 150);
    }, { passive: false });
    window.addEventListener("wheel", function (e) {
      if (from === null && side.classList.contains("is-open")) from = window.scrollY;
      if (rest && Math.abs(e.deltaY) > Math.abs(e.deltaX)) { rest = 0; follow(); }
    }, { passive: true });
    window.addEventListener("keydown", function () { if (frame) follow(); });

    window.addEventListener("scroll", function () {
      last = performance.now();
      refresh();
      // Older browsers, without scroll timelines.
      if (!line && !swipe && !frame && !rest && pairs && pairs.length) place(match(window.scrollY, 0));
      // Scrolling on from an open book puts it back on the shelf.
      if (from !== null && !wide.matches && Math.abs(window.scrollY - from) > 20) { away = true; show(); }
    }, { passive: true });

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
      renew();
      swipe = from = null;
      side.classList.toggle("is-open", !!row);
      front.textContent = "";
      what.textContent = row ? row.dataset.title + " by " + row.dataset.author : many();
      if (!row) return follow();
      front.append(large(row)());
      if (wide.matches) return;
      // Close it, and the shelf is where the book stands.
      far = reach();
      place(Math.max(0, Math.min(far, row.spot.offsetLeft - (shelf.clientWidth - row.spot.offsetWidth) / 2)));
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
    window.addEventListener("resize", function () {
      if (lines() !== count) return refit();
      if (count && resized()) anew = true;
      refresh();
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
