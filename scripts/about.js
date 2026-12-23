// The About page. Beside the text, a globe shows where it's day and night right
// now, with Lisbon marked. Drag to turn it, double tap to bring it back. The book being read has a small cover in the text,
// and pointing at it swaps the globe for the full one.

(function () {
  "use strict";

  var side = document.querySelector(".js-side");
  if (!side) return;
  var canvas = side.querySelector(".daylight"), label = side.querySelector(".daylight__label"), front = side.querySelector(".about__cover");
  var book = document.querySelector(".js-book"), mini = book.querySelector("canvas");
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var RAD = Math.PI / 180, LISBON = { lon: -9.14, lat: 38.72 }, START = { lon: -14, lat: 24 };
  var cam = { lon: START.lon, lat: START.lat };
  var world = null, img = null, spot = null, c = null, grain = null;
  var cells = new Globe.Cells(canvas), ctx = cells.ctx, size = { w: 0, h: 0 };
  var sweep = null;      // the last day running past, as the page opens
  var drag = null, glide = null, trip = null, twice = Globe.twice();
  var soft = 0;          // 0 crisp, 1 fading cells while it moves, see globe.js
  var due = false, last = 0, was = "";

  // ── Colours ──

  function luma(rgb) {
    var v = rgb.match(/[\d.]+/g).map(Number);
    return v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11;
  }

  function look() {
    var cs = getComputedStyle(document.body);
    c = { text: cs.color, bg: cs.backgroundColor, dark: luma(cs.color) > luma(cs.backgroundColor) };
  }

  // ── Globe ──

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

  function resize() {
    var dpr = Math.min(3, window.devicePixelRatio || 1);
    size = { w: canvas.clientWidth, h: canvas.clientHeight };
    canvas.width = Math.round(size.w * dpr); canvas.height = Math.round(size.h * dpr);
    wake();
  }

  function draw(ms) {
    var w = size.w, h = size.h;
    if (!world || !w || !h) return;
    ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
    ctx.clearRect(0, 0, w, h);

    var r = Math.min(w, h) / 2 - 2, g = cells.grid(w, h, Math.max(3, Math.round(r * 2 / 135))), cell = g.c;
    var sin = Math.sin(cam.lat * RAD), cos = Math.cos(cam.lat * RAD);
    // The sun, as seen from here: how high it is somewhere is then one product.
    var s = sun(ms), turn = (s.lon - cam.lon) * RAD, flat = Math.cos(s.lat) * Math.cos(turn);
    var sx = Math.cos(s.lat) * Math.sin(turn), sy = Math.sin(s.lat) * cos - flat * sin, sz = Math.sin(s.lat) * sin + flat * cos;

    if (!grain || grain.length !== g.nx * g.ny || grain.nx !== g.nx) {
      grain = new Float32Array(g.nx * g.ny); grain.nx = g.nx;
      for (var q = 0; q < grain.length; q++) grain[q] = noise(q % g.nx, Math.floor(q / g.nx));
    }
    var under = Globe.seenFrom(world, cam.lon);
    cells.begin(g);
    var dots = cells.dots, squares = cells.squares;
    for (var j = 0, n = 0; j < g.ny; j++) {
      for (var i = 0; i < g.nx; i++, n++) {
        for (var k = soft < 1 ? 0 : 1; k < (soft ? 5 : 1); k++) {
          var x = (g.ox + (i + Globe.POINTS[k][0]) * cell - w / 2) / r, y = (h / 2 - g.oy - (j + Globe.POINTS[k][1]) * cell) / r, d = x * x + y * y;
          if (d > 1) continue;
          var z = Math.sqrt(1 - d), part = k ? soft / 4 : 1 - soft;
          var land = under(x, z * cos - y * sin, y * cos + z * sin) > 0;
          // Dusk is a scatter of both. On a light page it's the night that gets the ink.
          var lit = (x * sx + y * sy + z * sz) / 0.36 + 0.5 - grain[n];
          lit = k ? Math.max(0, Math.min(1, lit * 5 + 0.5)) : lit > 0 ? 1 : 0;
          var full = c.dark ? lit : 1 - lit;
          if (land) { squares[n] += part * full; dots[n] += part * (1 - full) * 0.5; }
          else dots[n] += part * (0.16 + 0.24 * full);
        }
      }
    }
    cells.end(g, c.text);

    // Lisbon, marked like the start of a route on /travels.
    var l = (LISBON.lon - cam.lon) * RAD, p = LISBON.lat * RAD;
    label.hidden = canvas.hidden || Math.sin(p) * sin + Math.cos(p) * cos * Math.cos(l) < 0.02;       // round the back
    if (label.hidden) return;
    var px = w / 2 + r * Math.cos(p) * Math.sin(l), py = h / 2 - r * (Math.sin(p) * cos - Math.cos(p) * sin * Math.cos(l));
    // It sits in a cell at rest, and slides freely in between.
    px += (g.ox + (Math.floor((px - g.ox) / cell) + 0.5) * cell - px) * (1 - soft);
    py += (g.oy + (Math.floor((py - g.oy) / cell) + 0.5) * cell - py) * (1 - soft);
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
    label.style.transform = "translate(" + x.toFixed(2) + "px, " + (spot.y - label.offsetHeight / 4).toFixed(2) + "px)";
  }

  // Runs only while something is moving.
  function wake() {
    if (due || !world || canvas.hidden) return;
    due = true;
    requestAnimationFrame(frame);
  }

  function frame(t) {
    due = false;
    var dt = last ? Math.min(60, t - last) : 16, ms = Date.now(), going = false;
    if (sweep) {
      if (!sweep.from) sweep.from = t;
      var k = Math.min(1, (t - sweep.from) / 1800);
      ms -= Math.pow(1 - k, 3) * 864e5;
      if (k === 1) sweep = null;
      going = true;
    }
    if (glide) {
      if (!Globe.coast(cam, glide, dt)) glide = null;
      going = true;
    }
    if (trip) {
      trip.t = still.matches ? 1 : Math.min(1, trip.t + dt / trip.ms);
      var e = 1 - Math.pow(1 - trip.t, 3);
      cam.lon = trip.lon + trip.dLon * e; cam.lat = trip.lat + trip.dLat * e;
      if (trip.t === 1) trip = null;
      going = true;
    }
    var at = cam.lon + "," + cam.lat;
    soft = going || at !== was ? Math.min(1, soft + dt / 100) : Math.max(0, soft - dt / 220);
    was = at;
    draw(ms);
    last = going || soft ? t : 0;
    if (last) wake();
  }

  canvas.addEventListener("pointerdown", function (e) {
    if (!world || e.button || !e.isPrimary) return;
    glide = sweep = trip = null;
    drag = { x: e.clientX, y: e.clientY, moved: 0, flick: new Globe.Flick() };
    drag.flick.add(e.timeStamp, cam.lon, cam.lat);
    canvas.setPointerCapture(e.pointerId);
    wake();
  });

  canvas.addEventListener("mousedown", function (e) { e.preventDefault(); });     // or it selects the text

  canvas.addEventListener("pointermove", function (e) {
    if (!drag || !e.isPrimary) return;
    var per = 1 / ((Math.min(size.w, size.h) / 2 - 2) * RAD);
    cam.lon -= (e.clientX - drag.x) * per;
    cam.lat = Math.max(-80, Math.min(80, cam.lat + (e.clientY - drag.y) * per));
    drag.moved += Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y);
    drag.x = e.clientX; drag.y = e.clientY;
    drag.flick.add(e.timeStamp, cam.lon, cam.lat);
    wake();
  });

  canvas.addEventListener("pointerup", function (e) {
    if (!drag || !e.isPrimary) return;
    var v = drag.flick.speed(e.timeStamp), tap = drag.moved < 6;
    drag = null;
    if (tap) { if (twice(e)) recentre(); }
    else if (!still.matches && (v.lon || v.lat)) glide = v;
    wake();
  });

  function recentre() {
    var dLon = ((START.lon - cam.lon + 540) % 360 + 360) % 360 - 180, dLat = START.lat - cam.lat;
    trip = { t: 0, ms: 450 + Math.min(650, Math.hypot(dLon, dLat) * 8), lon: cam.lon, lat: cam.lat, dLon: dLon, dLat: dLat };
  }

  canvas.addEventListener("pointercancel", function () { drag = null; });

  // ── The book ──
  // Engravings are always dark on light, see reading.js.

  function tint(g, w, h) {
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
    if (!on) wake();
  }

  book.addEventListener("pointerenter", function (e) { if (e.pointerType !== "touch") show(true); });
  book.addEventListener("pointerleave", function () { show(false); });
  book.addEventListener("focus", function () { if (book.matches(":focus-visible")) show(true); });
  book.addEventListener("blur", function () { show(false); });

  // ── Wiring ──

  look();
  img = new Image();
  img.onload = paintBook;
  img.src = book.dataset.cover;

  new MutationObserver(function () { look(); wake(); paintBook(); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", function () { resize(); paintBook(); });
  new ResizeObserver(place).observe(label);        // the temperature arrives late
  setInterval(wake, 60000);

  fetch("/data/world.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (raw) {
      world = Globe.decode(raw);
      if (!still.matches) sweep = {};
      resize();
    })
    .catch(function () { canvas.remove(); label.hidden = false; });
})();
