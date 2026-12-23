// The picture on the Work page: a block for each day, a column for each week from
// Monday down, darker the more tokens AI models wrote for me that day.
// Point at a day, or tap it, to read it.

(function () {
  "use strict";

  var box = document.querySelector(".js-tokens");
  if (!box) return;
  var canvas = box.querySelector("canvas"), art = canvas.parentNode, wide = matchMedia("(min-width: 1100px)"), say = box.querySelector("figcaption"), ctx = canvas.getContext("2d");
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var DAYS = canvas.dataset.days.split(",").map(Number), START = Date.parse(canvas.dataset.start), title = say.innerHTML;
  var MOST = Math.max.apply(null, DAYS);

  // A day is 2 by 10 cells, with about one cell between it and the next. On small
  // screens it's as tall as fills the height the picture gets on every page.
  var WIDE = 2, TALL = 10, WEEKS = Math.ceil(DAYS.length / 7), W = WEEKS * (WIDE + 1) - 1, H = 7 * (TALL + 1) - 1;
  var cell = 0, across = 0, down = 0;      // a cell, and from one day to the next, in device pixels
  var from = 0, due = false, near = -1;

  function noise(x, y) {
    var n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return n - Math.floor(n);
  }

  // Cells are a whole number of device pixels, so they stay crisp. What that
  // leaves over goes between the days, so the picture still fills its column.
  function resize() {
    var dpr = Math.min(3, window.devicePixelRatio || 1);
    var room = window.innerHeight - 11.5 * parseFloat(getComputedStyle(box).lineHeight);
    var full = art.clientWidth, high = wide.matches ? 0 : art.clientHeight;
    cell = Math.max(2, Math.floor(Math.min(10, full / W, high ? Infinity : Math.max(240, room) / H) * dpr));
    across = Math.min(cell * (WIDE + 1.6), WEEKS > 1 ? (Math.floor(full * dpr) - cell * WIDE) / (WEEKS - 1) : 0);
    TALL = high ? Math.max(3, Math.floor((high * dpr - 6 * (across - cell * WIDE)) / 7 / cell)) : 10;
    down = Math.round(across - cell * WIDE + cell * TALL);
    canvas.width = Math.round(across * (WEEKS - 1)) + cell * WIDE; canvas.height = down * 6 + cell * TALL;
    canvas.style.width = canvas.width / dpr + "px"; canvas.style.height = canvas.height / dpr + "px";
    wake();
  }

  function wake() {
    if (due) return;
    due = true;
    requestAnimationFrame(draw);
  }

  function draw(t) {
    due = false;
    if (!from) from = t;
    var moving = false;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = getComputedStyle(box).color;
    DAYS.forEach(function (tokens, n) {
      var week = Math.floor(n / 7), x = Math.round(week * across), y = n % 7 * down;
      if (n === near) {
        ctx.fillRect(x, y, WIDE * cell, TALL * cell);
        return;
      }
      var full = tokens ? 0.28 + 0.72 * Math.sqrt(tokens / MOST) : 0.14;
      for (var j = 0; j < TALL; j++) for (var i = 0; i < WIDE; i++) {
        // They fill in from left to right as the page opens.
        var k = still.matches ? 1 : Math.max(0, Math.min(1, (t - from - (week * 3 + i) * 4 - noise(week * 3 + i, n % 7 * 11 + j) * 160) / 300));
        if (k < 1) moving = true;
        if (!k) continue;
        var side = Math.min(cell - 1, Math.max(1, Math.round(full * (1 - Math.pow(1 - k, 3)) * cell)));
        var edge = (cell - side) >> 1;
        ctx.fillRect(x + i * cell + edge, y + j * cell + edge, side, side);
      }
    });
    if (moving) wake();
  }

  function many(tokens) {
    return !tokens ? "No tokens" : tokens < 1e6 ? Math.round(tokens / 1e3) + "K" : (tokens / 1e6).toFixed(1) + "M";
  }

  function point(e) {
    var r = canvas.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * canvas.width, y = (e.clientY - r.top) / r.height * canvas.height;
    var n = x < 0 || y < 0 || x >= canvas.width || y >= canvas.height ? -1 : Math.floor(x / across) * 7 + Math.floor(y / down);
    show(n < DAYS.length ? n : -1);
  }

  function show(n) {
    if (n === near) return;
    near = n;
    if (n < 0) say.innerHTML = title;
    else {
      var day = new Date(START + n * 864e5).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
      say.innerHTML = many(DAYS[n]) + ' <span class="tokens__what">on ' + day.replace(",", "") + "</span>";
    }
    wake();
  }

  canvas.addEventListener("pointermove", point);
  canvas.addEventListener("pointerdown", point);
  canvas.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") show(-1); });
  // On a phone the day stays until you tap somewhere else.
  document.addEventListener("pointerdown", function (e) { if (e.target !== canvas) show(-1); });

  new MutationObserver(wake).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", resize);
  resize();
})();
