// The About page. Beside the text, a globe shows where it's day and night right
// now, with Lisbon marked. Drag to turn it. The book being read has a small cover in the text,
// and pointing at it swaps the globe for the full one.

(function () {
  "use strict";

  var side = document.querySelector(".js-side");
  if (!side) return;
  var canvas = side.querySelector(".daylight"), label = side.querySelector(".daylight__label"), front = side.querySelector(".about__cover");
  var book = document.querySelector(".js-book"), mini = book.querySelector("canvas");
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var RAD = Math.PI / 180, LISBON = { lon: -9.14, lat: 38.72 }, cam = { lon: -14, lat: 24 };
  var world = null, img = null, run = 0, spot = null;

  // ── Colours ──

  function luma(rgb) {
    var v = rgb.match(/[\d.]+/g).map(Number);
    return v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11;
  }

  function look() {
    var cs = getComputedStyle(document.body);
    return { text: cs.color, bg: cs.backgroundColor, dark: luma(cs.color) > luma(cs.backgroundColor) };
  }

  // ── Globe ──

  // The same data as /travels, see travels.js.
  function decode(raw) {
    var grid = new Uint8Array(raw.w * raw.h), at = 0, i = 0;
    var alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    function next() {
      var n = 0, shift = 0, v;
      do { v = alphabet.indexOf(raw.runs[i++]); n |= (v & 31) << shift; shift += 5; } while (v & 32);
      return n;
    }
    while (i < raw.runs.length) {
      var id = next(), run = next();
      grid.fill(id, at, at + run);
      at += run;
    }
    return { w: raw.w, h: raw.h, grid: grid };
  }

  function isLand(lon, lat) {
    var x = ((Math.floor((lon + 180) / 360 * world.w) % world.w) + world.w) % world.w;
    var y = Math.min(world.h - 1, Math.max(0, Math.floor((90 - lat) / 180 * world.h)));
    return world.grid[y * world.w + x] > 0;
  }

  // Where the sun is straight overhead, good to a fraction of a degree.
  function sun(ms) {
    var d = ms / 864e5 - 10957.5;                       // days since noon on 1 January 2000
    var g = (357.529 + 0.98560028 * d) * RAD, q = 280.459 + 0.98564736 * d;
    var l = (q + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * RAD, tilt = 23.439 * RAD;
    var ra = Math.atan2(Math.cos(tilt) * Math.sin(l), Math.cos(l)) / RAD;
    return { lat: Math.asin(Math.sin(tilt) * Math.sin(l)), lon: ra - (18.697374558 + 24.06570982441908 * d) * 15 };
  }

  function noise(x, y) {
    var n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return n - Math.floor(n);
  }

  function draw(ms) {
    var w = canvas.clientWidth, h = canvas.clientHeight, dpr = Math.min(3, window.devicePixelRatio || 1);
    if (!world || !w || !h) return;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    var ctx = canvas.getContext("2d"), c = look();
    ctx.scale(canvas.width / w, canvas.height / h);

    var r = Math.min(w, h) / 2 - 2, cell = Math.max(3, Math.round(r * 2 / 135)), gap = cell > 3 ? 1 : 0.6, dot = cell > 3 ? 1.5 : 1;
    var nx = Math.floor(w / cell), ny = Math.floor(h / cell), ox = (w - nx * cell) / 2, oy = (h - ny * cell) / 2;
    var sin = Math.sin(cam.lat * RAD), cos = Math.cos(cam.lat * RAD), s = sun(ms);
    var paths = [new Path2D(), new Path2D(), new Path2D(), new Path2D()];

    for (var j = 0; j < ny; j++) {
      for (var i = 0; i < nx; i++) {
        var x = (ox + (i + 0.5) * cell - w / 2) / r, y = (h / 2 - oy - (j + 0.5) * cell) / r, d = x * x + y * y;
        if (d > 1) continue;
        var z = Math.sqrt(1 - d), lat = Math.asin(y * cos + z * sin), lon = cam.lon + Math.atan2(x, z * cos - y * sin) / RAD;
        var up = Math.sin(lat) * Math.sin(s.lat) + Math.cos(lat) * Math.cos(s.lat) * Math.cos((lon - s.lon) * RAD);
        // Dusk is a scatter of both. On a light page it's the night that gets the ink.
        var full = noise(i, j) < up / 0.36 + 0.5 === c.dark;
        var lv = isLand(lon, lat / RAD) ? (full ? 3 : 2) : (full ? 1 : 0), big = lv === 3 ? cell - gap : dot;
        paths[lv].rect(ox + i * cell + (cell - big) / 2, oy + j * cell + (cell - big) / 2, big, big);
      }
    }
    ctx.fillStyle = c.text;
    [0.16, 0.4, 0.5, 1].forEach(function (alpha, lv) { ctx.globalAlpha = alpha; ctx.fill(paths[lv]); });
    ctx.globalAlpha = 1;

    // Lisbon, marked like the start of a route on /travels.
    var l = (LISBON.lon - cam.lon) * RAD, p = LISBON.lat * RAD;
    label.hidden = Math.sin(p) * sin + Math.cos(p) * cos * Math.cos(l) < 0.02;       // round the back
    if (label.hidden) return;
    var px = w / 2 + r * Math.cos(p) * Math.sin(l), py = h / 2 - r * (Math.sin(p) * cos - Math.cos(p) * sin * Math.cos(l));
    px = ox + (Math.floor((px - ox) / cell) + 0.5) * cell; py = oy + (Math.floor((py - oy) / cell) + 0.5) * cell;
    [[2.5, c.bg], [1.5, c.text], [0.5, c.bg]].forEach(function (q) {
      ctx.fillStyle = q[1]; ctx.fillRect(px - cell * q[0], py - cell * q[0], cell * q[0] * 2, cell * q[0] * 2);
    });
    spot = { x: px, y: canvas.offsetTop + py, off: cell * 3, w: w };
    place();
  }

  // The label goes on whichever side of Lisbon has room, its first line level with it.
  function place() {
    if (!spot || label.hidden) return;
    var x = spot.x + spot.off, wide = label.offsetWidth;
    if (x + wide > spot.w) x = Math.max(0, spot.x - spot.off - wide);
    label.style.transform = "translate(" + Math.round(x) + "px, " + Math.round(spot.y - label.offsetHeight / 4) + "px)";
  }

  function now() { run++; draw(Date.now()); }

  // As the page opens, the last day runs past and stops at now.
  function sweep() {
    if (still.matches) return now();
    var mine = ++run, start = null;
    requestAnimationFrame(function step(t) {
      if (run !== mine) return;
      if (start === null) start = t;
      var k = Math.min(1, (t - start) / 1800);
      draw(Date.now() - Math.pow(1 - k, 3) * 864e5);
      if (k < 1) requestAnimationFrame(step);
    });
  }

  var drag = null;

  canvas.addEventListener("pointerdown", function (e) {
    if (!world || e.button || !e.isPrimary) return;
    now();      // stops whatever was moving
    drag = { x: e.clientX, y: e.clientY, t: e.timeStamp, v: 0, due: false };
    canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener("mousedown", function (e) { e.preventDefault(); });     // or it selects the text

  canvas.addEventListener("pointermove", function (e) {
    if (!drag || !e.isPrimary) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y, dt = Math.max(1, e.timeStamp - drag.t);
    var per = 1 / ((Math.min(canvas.clientWidth, canvas.clientHeight) / 2 - 2) * RAD);
    drag.x = e.clientX; drag.y = e.clientY; drag.t = e.timeStamp;
    cam.lon -= dx * per; cam.lat = Math.max(-80, Math.min(80, cam.lat + dy * per));
    drag.v = drag.v * 0.6 - dx * per / dt * 0.4;
    if (drag.due) return;
    drag.due = true;
    var d = drag;
    requestAnimationFrame(function () { d.due = false; now(); });
  });

  canvas.addEventListener("pointerup", function (e) {
    if (!drag || !e.isPrimary) return;
    var v = Math.max(-0.3, Math.min(0.3, drag.v)), held = e.timeStamp - drag.t > 60, last = null;
    drag = null;
    if (held || still.matches) return;
    requestAnimationFrame(function () {      // after the last move has drawn
      var mine = ++run;
      requestAnimationFrame(function step(t) {
        if (run !== mine) return;
        var dt = last === null ? 16 : Math.min(60, t - last);
        last = t; cam.lon += v * dt; v *= Math.exp(-dt / 260);
        draw(Date.now());
        if (Math.abs(v) > 0.003) requestAnimationFrame(step);
      });
    });
  });

  canvas.addEventListener("pointercancel", function () { drag = null; });

  // ── The book ──
  // Engravings are always dark on light, see reading.js.

  function tint(g, w, h) {
    var c = look();
    g.globalCompositeOperation = "source-in";
    g.fillStyle = c.dark ? c.bg : c.text; g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = "destination-over";
    g.fillStyle = c.dark ? c.text : c.bg; g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = "source-over";
  }

  function paintBook() {
    if (!img || !img.naturalWidth) return;
    var g = front.getContext("2d");
    front.width = img.naturalWidth; front.height = img.naturalHeight;
    g.drawImage(img, 0, 0);
    tint(g, front.width, front.height);

    // The small one is too small for dots, so they blend into greys.
    var dpr = window.devicePixelRatio || 1;
    mini.width = Math.round(mini.clientWidth * dpr); mini.height = Math.round(mini.clientHeight * dpr);
    if (!mini.width || !mini.height) return;
    g = mini.getContext("2d");
    g.imageSmoothingQuality = "high";
    g.drawImage(img, 0, 0, mini.width, mini.height);
    tint(g, mini.width, mini.height);
  }

  function show(on) {
    if (on && !(img && img.naturalWidth)) return;
    front.hidden = !on; canvas.hidden = label.hidden = on;
    if (!on) now();
  }

  book.addEventListener("pointerenter", function (e) { if (e.pointerType !== "touch") show(true); });
  book.addEventListener("pointerleave", function () { show(false); });
  book.addEventListener("focus", function () { if (book.matches(":focus-visible")) show(true); });
  book.addEventListener("blur", function () { show(false); });

  // ── Wiring ──

  img = new Image();
  img.onload = paintBook;
  img.src = book.dataset.cover;

  new MutationObserver(function () { now(); paintBook(); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", function () { now(); paintBook(); });
  new ResizeObserver(place).observe(label);        // the temperature arrives late
  setInterval(now, 60000);

  fetch("/data/world.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (raw) { world = decode(raw); sweep(); })
    .catch(function () { canvas.remove(); label.hidden = false; });
})();
