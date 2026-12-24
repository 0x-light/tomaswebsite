// Covers for /library, engraved in one colour by scripts/engrave.py or the cover
// picker (scripts/cover-picker.html). They stand on a shelf, the one I'm reading first,
// then favourites, with the icons they have in the table: beside it on wide screens,
// and above it on small ones, in rows you swipe along. Opening a book puts its cover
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
    it.canvas.ready = new Promise(function (done) {
      it.img.onload = function () { paint(it); done(); };
      it.img.onerror = done;
    });
    it.canvas.load = function () { if (!it.img.src) it.img.src = "/public/covers/" + row.dataset.slug + fit[1] + ".png?v=" + ENGRAVING + "-" + id; };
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

    // The one I'm reading, then favourites, then the table's order and filter.
    function arrange() {
      var shown = rows.filter(function (r) { return !r.hidden; }).sort(function (a, b) {
        return ("reading" in b.dataset) - ("reading" in a.dataset) || ("favourite" in b.dataset) - ("favourite" in a.dataset) || a.rowIndex - b.rowIndex;
      });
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
      shelf.scrollLeft = 0;
      watch();
    }

    function open(row) {
      var btn = row.querySelector(".xrow__toggle");
      row.classList.remove("is-near");
      btn.click();
      if (matchMedia("(hover: hover)").matches) btn.focus({ preventScroll: true });      // so the arrow keys carry on from here
      row.scrollIntoView({ block: "nearest" });
    }

    // They all fill in together once the ones you can see are here, or most of them.
    function unveil() {
      var seen = shelf.getBoundingClientRect(), covers = [].filter.call(shelf.querySelectorAll(".cover"), function (c) {
        var r = c.getBoundingClientRect();
        return r.top < Math.min(window.innerHeight, seen.bottom) && r.bottom > 0 && r.left < seen.right && r.right > seen.left;
      });
      covers.forEach(function (c) { c.load(); });
      Fill.uncover(shelf.parentNode, shelf, Promise.race([
        Promise.all(covers.map(function (c) { return c.ready; })),
        new Promise(function (late) { setTimeout(late, 1200); })
      ]));
    }

    var shown = null;      // the open book
    function show() {
      var row = tbody.querySelector(".xrow.is-open"), id = row && picks[row.dataset.slug];
      side.classList.toggle("is-open", !!id);
      front.textContent = "";
      what.textContent = id ? row.dataset.title + " by " + row.dataset.author : many();
      if (!id) { shown = null; return; }
      var tall = wide.matches ? 480 : shelf.clientHeight >= 240 ? 240 : 120;
      row.big = row.big || {};
      var big = row.big[tall] = row.big[tall] || cover(row, id, tall);
      front.append(big);
      if (shown !== row) Fill.uncover(front, big, big.ready, 2);
      shown = row;
      // Close it, and the shelf is where the book stands.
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
    window.addEventListener("resize", function () { if (lines() !== count) refit(); });

    new MutationObserver(function (list) {
      var moved = list.some(function (m) { return m.type === "childList" ? m.target === tbody : m.target.classList.contains("xrow"); });
      if (moved) { arrange(); show(); }
    }).observe(tbody, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });

    new MutationObserver(function () { colours(); art.forEach(paint); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    show();
    if (!shown) unveil();
  }

  fetch("/data/covers.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(start)
    .catch(function () {});      // the page works without them
})();
