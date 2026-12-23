// The About page. Beside the text, or above it on small screens, a globe shows
// where it's day and night right now, with Lisbon marked. Drag to turn it, double
// tap to bring it back. The text has two small pictures in it, the family arms and
// the cover of the book being read. Pointing at one swaps the globe for it, large.
// The arms (scripts/crest.py) aren't a link, so tapping them does too.

(function () {
  "use strict";

  var side = document.querySelector(".js-side");
  if (!side) return;
  var canvas = side.querySelector(".daylight"), label = side.querySelector(".daylight__label"), front = side.querySelector(".about__cover");
  var arms = side.querySelector(".about__crest"), crest = document.querySelector(".js-crest"), shield = crest.querySelector("canvas"), drawn = null, tiny = null;
  var book = document.querySelector(".js-book"), mini = book.querySelector("canvas");
  var still = matchMedia("(prefers-reduced-motion: reduce)");
  var RAD = Math.PI / 180, LISBON = { lon: -9.14, lat: 38.72 }, START = { lon: -14, lat: 24 };
  var cam = { lon: START.lon, lat: START.lat };
  var world = null, img = null, spot = null, c = null, grain = null;
  var cells = new Globe.Cells(canvas), ctx = cells.ctx, size = { w: 0, h: 0 };
  var sweep = null;      // the last day running past, as the page opens
  var drag = null, glide = null, trip = null, twice = Globe.twice();
  var loose = 0;         // 0 Lisbon sits in a cell, 1 it slides freely, while the globe moves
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
        var x = (g.ox + (i + 0.5) * cell - w / 2) / r, y = (h / 2 - g.oy - (j + 0.5) * cell) / r, d = x * x + y * y;
        if (d > 1) continue;
        var z = Math.sqrt(1 - d), land = under(x, z * cos - y * sin, y * cos + z * sin) > 0;
        // Dusk is a scatter of both. On a light page it's the night that gets the ink.
        var lit = (x * sx + y * sy + z * sz) / 0.36 + 0.5 > grain[n], full = lit === c.dark;
        if (land && full) squares[n] = 1;
        else dots[n] = land ? 0.5 : full ? 0.4 : 0.16;
      }
    }
    cells.end(g, c.text);

    // Lisbon, marked like the start of a route on /travels.
    var l = (LISBON.lon - cam.lon) * RAD, p = LISBON.lat * RAD;
    label.hidden = canvas.hidden || Math.sin(p) * sin + Math.cos(p) * cos * Math.cos(l) < 0.02;       // round the back
    if (label.hidden) return;
    var px = w / 2 + r * Math.cos(p) * Math.sin(l), py = h / 2 - r * (Math.sin(p) * cos - Math.cos(p) * sin * Math.cos(l));
    // It sits in a cell at rest and slides freely in between, always on whole pixels.
    px += (g.ox + Math.floor((px - g.ox) / cell) * cell - px + cell / 2) * (1 - loose);
    py += (g.oy + Math.floor((py - g.oy) / cell) * cell - py + cell / 2) * (1 - loose);
    px = Math.round((px - cell / 2) * g.dpr) / g.dpr + cell / 2; py = Math.round((py - cell / 2) * g.dpr) / g.dpr + cell / 2;
    [[2.5, c.bg], [1.5, c.text], [0.5, c.bg]].forEach(function (q) {
      ctx.fillStyle = q[1]; ctx.fillRect(px - cell * q[0], py - cell * q[0], cell * q[0] * 2, cell * q[0] * 2);
    });
    spot = { x: canvas.offsetLeft + px, y: canvas.offsetTop + py, off: cell * 3, w: side.clientWidth };
    place();
  }

  // The label goes on whichever side of Lisbon has room, its first line level with it.
  function place() {
    if (!spot || label.hidden) return;
    var x = spot.x + spot.off, wide = label.offsetWidth;
    if (x + wide > spot.w) x = Math.max(0, spot.x - spot.off - wide);
    label.style.transform = "translate(" + Math.round(x) + "px, " + Math.round(spot.y - label.offsetHeight / 4) + "px)";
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
    loose = going || at !== was ? Math.min(1, loose + dt / 100) : Math.max(0, loose - dt / 220);
    was = at;
    draw(ms);
    last = going || loose ? t : 0;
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
  // Engravings are always dark on light, see library.js.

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

  // ── The arms ──
  // Black ink on white paper, cut out along their edge.

  function dye(cv) {
    var g = cv.getContext("2d"), px = g.getImageData(0, 0, cv.width, cv.height), d = px.data;
    var a = c.text.match(/[\d.]+/g).map(Number), b = c.bg.match(/[\d.]+/g).map(Number);
    var ink = c.dark ? b : a, paper = c.dark ? a : b;
    for (var i = 0; i < d.length; i += 4) {
      for (var j = 0, k = d[i] / 255; j < 3; j++) d[i + j] = ink[j] + (paper[j] - ink[j]) * k;
    }
    g.putImageData(px, 0, 0);
  }

  function paintCrest() {
    if (!drawn || !drawn.naturalWidth) return;
    arms.width = drawn.naturalWidth; arms.height = drawn.naturalHeight;
    arms.getContext("2d").drawImage(drawn, 0, 0);
    dye(arms);
  }

  // The one in the text has shades of grey. Its leaves, the top seven of eighteen
  // lines, are only a shape, in the colour of the text.
  function paintShield() {
    if (!tiny || !tiny.naturalWidth) return;
    var k = Math.max(1, Math.ceil(window.devicePixelRatio || 1)), g;
    shield.width = 11 * k; shield.height = 18 * k;
    g = shield.getContext("2d");
    g.imageSmoothingQuality = "high";
    g.drawImage(tiny, 0, 0, shield.width, shield.height);
    dye(shield);
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = c.text; g.fillRect(0, 0, shield.width, 7 * k);
    g.globalCompositeOperation = "source-over";
  }

  // The finer of the two whose dots are a whole number of this screen's pixels.
  function fetchCrest() {
    var real = parseFloat(getComputedStyle(arms).getPropertyValue("--tall")) * (window.devicePixelRatio || 1);
    var src = real % 480 && real % 360 === 0 ? crest.dataset.medium : crest.dataset.crest;
    if (drawn && drawn.getAttribute("src") === src) return paintCrest();
    drawn = new Image();
    drawn.onload = paintCrest;
    drawn.src = src;
  }

  // ── Swapping them for the globe ──

  function show(what) {
    if (what === front && !(img && img.naturalWidth) || what === arms && !(drawn && drawn.naturalWidth)) return;
    front.hidden = what !== front; arms.hidden = what !== arms;
    canvas.hidden = label.hidden = !!what;
    if (!what) wake();
  }

  [[book, front], [crest, arms]].forEach(function (pair) {
    var small = pair[0];
    small.addEventListener("pointerenter", function (e) { if (e.pointerType !== "touch") show(pair[1]); });
    small.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") show(null); });
    small.addEventListener("focus", function () { if (small.matches(":focus-visible")) show(pair[1]); });
    small.addEventListener("blur", function () { show(null); });
  });

  // With a finger: tap the arms to open them, and anywhere to close them.
  var touch = false;
  document.addEventListener("pointerdown", function (e) { touch = e.pointerType === "touch"; }, true);
  document.querySelector("main").addEventListener("click", function (e) {
    if (touch) show(crest.contains(e.target) && arms.hidden ? arms : null);
  });

  // ── Wiring ──

  look();
  img = new Image();
  img.onload = paintBook;
  img.src = book.dataset.cover;
  fetchCrest();
  tiny = new Image();
  tiny.onload = paintShield;
  tiny.src = crest.dataset.small;

  new MutationObserver(function () { look(); wake(); paintBook(); paintCrest(); paintShield(); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", function () { resize(); paintBook(); fetchCrest(); paintShield(); });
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
