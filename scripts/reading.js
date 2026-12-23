// Covers for /reading, engraved in one colour by the cover picker
// (scripts/cover-picker.html). On wide screens they stand on a shelf beside
// the table, and opening a book swaps the shelf for its cover. On narrow ones
// the cover sits in the open note. Books without a cover are left out.

(function () {
  "use strict";

  var tbody = document.querySelector(".tbl--books tbody"), page = document.querySelector(".page--reading");
  if (!tbody || !page) return;

  var ENGRAVING = 2;      // raise it when every cover is engraved anew, so browsers fetch them again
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
    c.style.width = c.width / c.height * it.tall + "px";
  }

  // The finest engraving whose dots are a whole number of this screen's pixels.
  function size(tall) {
    var real = tall * (window.devicePixelRatio || 1);
    return [[480, ""], [240, "-medium"]].filter(function (s) { return real % s[0] === 0; }).concat([[120, "-small"]])[0];
  }

  function cover(row, id, tall) {
    var it = { canvas: document.createElement("canvas"), img: new Image() };
    it.canvas.className = "cover";
    var fit = size(tall);
    it.canvas.width = fit[0] / 1.5; it.canvas.height = fit[0];
    it.tall = tall;
    it.img.onload = function () { paint(it); };
    it.img.src = "/public/covers/" + row.dataset.slug + fit[1] + ".png?v=" + ENGRAVING + "-" + id;
    art.push(it);
    return it.canvas;
  }

  function start(picks) {
    var rows = Array.prototype.slice.call(tbody.querySelectorAll(".xrow")).filter(function (r) { return picks[r.dataset.slug]; });
    if (!rows.length) return;

    // The table does all of this too, so the shelf stays out of the tab order.
    var side = document.createElement("div"), shelf = document.createElement("div"), front = document.createElement("div");
    side.className = "covers"; shelf.className = "covers__shelf"; front.className = "covers__front";
    side.setAttribute("aria-hidden", "true");
    side.append(shelf, front);
    page.append(side);
    colours();

    rows.forEach(function (row) {
      var spot = document.createElement("div");
      spot.title = row.dataset.title;
      spot.append(cover(row, picks[row.dataset.slug], 120));
      spot.addEventListener("click", function () { open(row); });
      spot.addEventListener("mouseenter", function () { row.classList.add("is-near"); });
      spot.addEventListener("mouseleave", function () { row.classList.remove("is-near"); });
      row.addEventListener("mouseenter", function () { spot.classList.add("is-near"); });
      row.addEventListener("mouseleave", function () { spot.classList.remove("is-near"); });
      row.spot = spot;
      shelf.append(spot);
    });

    function open(row) {
      var btn = row.querySelector(".xrow__toggle");
      row.classList.remove("is-near");
      btn.click();
      btn.focus({ preventScroll: true });      // so the arrow keys carry on from here
      row.scrollIntoView({ block: "nearest" });
    }

    function show() {
      var row = tbody.querySelector(".xrow.is-open"), id = row && picks[row.dataset.slug];
      shelf.hidden = !!id; front.hidden = !id;
      front.textContent = "";
      if (!id) return;
      if (!row.big) {
        row.big = cover(row, id, 480);
        var cell = row.nextElementSibling.firstElementChild, copy = cover(row, id, 240);
        copy.setAttribute("aria-hidden", "true");
        cell.prepend(copy);
      }
      front.append(row.big);
    }

    front.addEventListener("click", function () {
      var row = tbody.querySelector(".xrow.is-open");
      if (row) open(row);
    });
    tbody.addEventListener("rowtoggle", show);

    // The shelf follows the table's order and filter.
    new MutationObserver(function (list) {
      if (list.some(function (m) { return m.type === "childList" && m.target === tbody; })) {
        rows.sort(function (a, b) { return a.rowIndex - b.rowIndex; }).forEach(function (r) { shelf.append(r.spot); });
      }
      rows.forEach(function (r) { r.spot.hidden = r.hidden; });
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
