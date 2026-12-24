// The globe on /travels.
//
// Drawn on a fixed grid of cells, like the text around it. Each cell asks
// data/world.json which country is under it: other land is a dot, a country
// I've been to is a block, the open one is a solid block. Colour is only ever
// the theme's text on its background.
//
// The table is the source of truth: it says which countries were visited and
// which one is open. Everything here can also be read there.
(function () {
  "use strict";

  var box = document.querySelector(".js-world");
  if (!box) return;
  var canvas = box.querySelector("canvas");
  var raster = new Globe.Cells(canvas), ctx = raster.ctx;
  var still = matchMedia("(prefers-reduced-motion: reduce)");

  var RAD = Math.PI / 180;
  var LISBON = { lon: -9.14, lat: 38.72 };
  var START = { lon: -4, lat: 18, zoom: 1 };
  var CONTINENTS = {
    "Africa": { lon: 18, lat: 2, zoom: 1.3 },
    "Asia": { lon: 88, lat: 28, zoom: 1.15 },
    "Europe": { lon: 6, lat: 52, zoom: 2 },
    "North America": { lon: -92, lat: 42, zoom: 1.15 },
    "South America": { lon: -60, lat: -22, zoom: 1.35 },
    "Oceania": { lon: 150, lat: -26, zoom: 1.3 }
  };

  var rows = {};       // code → table row, for the countries I've been to
  document.querySelectorAll(".xrow[data-code]").forEach(function (r) { rows[r.dataset.code] = r; });

  var world = null;    // { w, h, grid, countries }
  var flags = null;    // { w, h, flags: { PT: shape } }
  var small = null;    // the small ones for the table
  var corner = null;   // where the flag goes
  var level = null;    // per country: 0 sea, 1 other land, 2 been, 3 selected, 4 been but dimmed
  var size = { w: 0, h: 0 };
  var colors = { bg: "#fff", text: "#000", font: "14px monospace", ch: 8 };

  var cam = { lon: START.lon, lat: START.lat, zoom: START.zoom };
  var aim = { lon: START.lon, lat: START.lat, zoom: START.zoom };
  var trip = null;     // the move to a country or continent
  var idle = false;    // drifting, until someone uses the globe or the table
  var over = false;    // pointing at the globe holds it still
  var glide = null;    // degrees per ms left over after a drag
  var view = "globe";
  var mix = 0;         // 0 globe, 1 map; in between, cells swap at random
  var open = null;     // the open country
  var route = null;    // the way there from Lisbon, see plan()
  var line = 0;        // how much of the route is drawn
  var fill = 0;        // then, how much of the country has filled in
  var hover = null;
  var dirty = false, last = 0;
  var spin = null;                       // the turn as the page opens
  var born = 0, age = Fill.on ? 0 : Fill.ALL;      // when it was first drawn, and how long ago that is

  // ── Data ──

  function decode(raw) {
    var out = Globe.decode(raw);
    var countries = [null];
    raw.countries.forEach(function (c) {
      countries.push({ code: c[0], name: c[1], lon: c[2], lat: c[3], reach: c[4], row: rows[c[0]] || null });
    });
    out.countries = countries;
    return out;
  }

  function idAt(lon, lat) { return Globe.idAt(world, lon, lat); }

  // ── Projections ──
  // Both work backwards, from a point on screen to a place, because every cell
  // has to be filled. `to` goes the other way, for labels and the route.

  var globe = {
    cell: function () { return Math.max(3, Math.round(Math.min(size.w, size.h) / 135)); },
    frame: function () {
      var r = (Math.min(size.w, size.h) / 2 - 2) * cam.zoom;
      return { r: r, sin: Math.sin(cam.lat * RAD), cos: Math.cos(cam.lat * RAD) };
    },
    from: function (px, py, f, out) {
      var x = (px - size.w / 2) / f.r, y = (size.h / 2 - py) / f.r, d = x * x + y * y;
      if (d > 1) return false;
      var z = Math.sqrt(1 - d);
      out.lat = Math.asin(y * f.cos + z * f.sin) / RAD;
      out.lon = cam.lon + Math.atan2(x, z * f.cos - y * f.sin) / RAD;
      return true;
    },
    to: function (lon, lat, f) {
      var l = (lon - cam.lon) * RAD, p = lat * RAD, c = Math.cos(p);
      var z = Math.sin(p) * f.sin + c * f.cos * Math.cos(l);
      return {
        x: size.w / 2 + f.r * c * Math.sin(l),
        y: size.h / 2 - f.r * (Math.sin(p) * f.cos - c * f.sin * Math.cos(l)),
        seen: z > 0.02
      };
    }
  };

  // Equal Earth: countries keep their true relative sizes. Centred on 11° E so
  // the edge falls in the Bering Strait, and cropped above Antarctica.
  var A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796, M = Math.sqrt(3) / 2, MID = 11;
  function eeY(t) { var t2 = t * t, t6 = t2 * t2 * t2; return t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)); }
  function eeD(t) { var t2 = t * t, t6 = t2 * t2 * t2; return A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2); }
  function theta(lat) { return Math.asin(M * Math.sin(lat * RAD)); }
  var TOP = eeY(theta(84)), BOTTOM = eeY(theta(-57)), LEFT = -2, RIGHT = 2.66;   // trims the empty Pacific

  var map = {
    cell: function () { return Math.max(2, Math.round(size.w / 190)); },
    frame: function () {
      var k = Math.min((size.w - 2) / (RIGHT - LEFT), size.h / (TOP - BOTTOM));
      return { k: k, x0: size.w / 2 - k * (LEFT + RIGHT) / 2, y0: size.h / 2 + k * (TOP + BOTTOM) / 2 };
    },
    from: function (px, py, f, out) {
      var x = (px - f.x0) / f.k, y = (f.y0 - py) / f.k;
      if (y > TOP || y < BOTTOM) return false;
      var t = y / A1;
      for (var i = 0; i < 5; i++) t -= (eeY(t) - y) / eeD(t);
      var lon = x * M * eeD(t) / Math.cos(t) / RAD;
      if (lon > 180 || lon < -180) return false;
      out.lat = Math.asin(Math.sin(t) / M) / RAD;
      out.lon = lon + MID;
      return true;
    },
    to: function (lon, lat, f) {
      var l = ((lon - MID + 540) % 360) - 180, t = theta(lat);
      return { x: f.x0 + f.k * l * RAD * Math.cos(t) / (M * eeD(t)), y: f.y0 - f.k * eeY(t), seen: true };
    }
  };

  // ── Drawing ──

  function noise(x, y) {
    var n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return n - Math.floor(n);
  }

  function cells(proj) { return raster.grid(size.w, size.h, proj.cell()); }

  // `keep` decides which cells this view owns while the two are swapping.
  function drawLand(proj, keep) {
    var f = proj.frame(), at = { lon: 0, lat: 0 }, g = cells(proj), c = g.c, nx = g.nx, ny = g.ny;
    var i, j, n, own = new Uint8Array(nx * ny), hits = new Uint8Array(world.countries.length);

    // The open country fills in from where the route lands.
    var land = open && fill < 1 ? proj.to(way(proj).end.lon, way(proj).end.lat, f) : null;
    var spread = land && fill * (open.reach * 2 + 3) * RAD * (f.r || f.k);

    var under = proj === globe && Globe.seenFrom(world, cam.lon);
    raster.begin(g);
    function ink(id, n, x, y) {
      var lv = level[id], k = age < Fill.ALL ? Fill.at(age, x / size.w, Fill.noise(n % nx, Math.floor(n / nx))) : 1;
      if (!k) return;
      if (lv === 3 && land && !(fill > 0 && Math.hypot(x - land.x, y - land.y) < spread)) lv = 2;
      if (lv === 0) raster.dots[n] = 0.16;
      else if (lv === 1) raster.dots[n] = 0.55;
      else if (k < 0.7) raster.dots[n] = lv === 4 ? 0.38 : 1;      // a block starts as a dot
      else if (lv === 3) raster.solid[n] = 1;
      else raster.squares[n] = lv === 2 ? 1 : 0.38;
    }

    for (j = 0, n = 0; j < ny; j++) {
      for (i = 0; i < nx; i++, n++) {
        if (keep && !keep(noise(i, j))) continue;
        var x = g.ox + (i + 0.5) * c, y = g.oy + (j + 0.5) * c, id;
        if (under) {      // globe.from and idAt in one, but much faster
          var a = (x - size.w / 2) / f.r, b = (size.h / 2 - y) / f.r, d = a * a + b * b;
          if (d > 1) continue;
          var z = Math.sqrt(1 - d);
          id = under(a, z * f.cos - b * f.sin, b * f.cos + z * f.sin);
        } else {
          if (!proj.from(x, y, f, at)) continue;
          id = idAt(at.lon, at.lat);
        }
        own[n] = id; hits[id] = 1;
        // Sea gets a faint dot on the globe, so it reads as a ball.
        if (id || proj === globe) ink(id, n, x, y);
      }
    }

    // A country smaller than a cell still gets one.
    if (!keep) world.countries.forEach(function (k, id) {
      if (!k || !k.row || hits[id]) return;
      var p = proj.to(k.lon, k.lat, f), i = Math.floor((p.x - g.ox) / c), j = Math.floor((p.y - g.oy) / c);
      if (p.seen && i >= 0 && j >= 0 && i < nx && j < ny) ink(id, j * nx + i, p.x, p.y);
    });
    raster.end(g, colors.text);

    // A line between neighbours that would otherwise blend into one.
    function border(n, m) {
      return own[n] && own[m] && own[n] !== own[m] && level[own[n]] > 1 && level[own[n]] === level[own[m]];
    }
    var back = Math.max(1, Math.round(c * 0.2 * g.dpr)) / g.dpr;
    ctx.globalCompositeOperation = "destination-out";
    for (j = 0, n = 0; j < ny; j++) {
      for (i = 0; i < nx; i++, n++) {
        if (!raster.squares[n] && !raster.solid[n]) continue;
        // Each line runs a little past its ends, so corners come out square.
        if (i + 1 < nx && border(n, n + 1)) ctx.fillRect(g.ox + (i + 1) * c - back, g.oy + j * c - back, back * 2, c + back * 2);
        if (j + 1 < ny && border(n, n + nx)) ctx.fillRect(g.ox + i * c - back, g.oy + (j + 1) * c - back, c + back * 2, back * 2);
      }
    }
    ctx.globalCompositeOperation = "source-over";
  }

  // The way from Lisbon to a country, as points a fraction of a degree apart.
  // It bows to one side, because a straight great circle to the middle of the
  // globe looks like a ruler, and it stops at the border. The flat map gets an
  // arc of its own: the real way to Fiji crosses the Arctic, which a flat map
  // can only show by running off one edge and back in at the other.
  function plan(to) {
    function vec(p) {
      var c = Math.cos(p.lat * RAD);
      return [c * Math.cos(p.lon * RAD), c * Math.sin(p.lon * RAD), Math.sin(p.lat * RAD)];
    }
    var u = vec(LISBON), v = vec(to), id = world.countries.indexOf(to), points = [];
    var w = Math.acos(Math.min(1, u[0] * v[0] + u[1] * v[1] + u[2] * v[2]));
    if (to.code === "PT") return { w: 0, globe: { points: [], end: to }, map: { points: [], end: to } };
    var side = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    var bow = 0.24 * Math.min(1, w) * (side[2] < 0 ? -1 : 1) / Math.sin(w);
    var steps = Math.max(24, Math.ceil(w / RAD * 3));
    for (var i = 0; i <= steps; i++) {
      var t = i / steps, s1 = Math.sin((1 - t) * w) / Math.sin(w), s2 = Math.sin(t * w) / Math.sin(w);
      var b = bow * Math.sin(Math.PI * t);
      var q = [0, 1, 2].map(function (n) { return u[n] * s1 + v[n] * s2 + side[n] * b; });
      var at = { lon: Math.atan2(q[1], q[0]) / RAD, lat: Math.asin(q[2] / Math.hypot(q[0], q[1], q[2])) / RAD };
      points.push(at);
      if (idAt(at.lon, at.lat) === id) break;
    }
    return { w: w, globe: { points: points, end: points[points.length - 1] }, map: planFlat(to, id) };
  }

  function planFlat(to, id) {
    var f = map.frame(), a = map.to(LISBON.lon, LISBON.lat, f), b = map.to(to.lon, to.lat, f);
    var dx = b.x - a.x, dy = b.y - a.y, points = [];
    // Bow towards the top of the map, or to the right when heading straight down.
    var turnTo = dx < 0 ? -1 : 1;
    var cx = (a.x + b.x) / 2 + dy * 0.36 * turnTo, cy = (a.y + b.y) / 2 - dx * 0.36 * turnTo;
    var steps = Math.max(24, Math.ceil(Math.hypot(dx, dy)));
    for (var i = 0; i <= steps; i++) {
      var t = i / steps, at = {};
      var x = (1 - t) * (1 - t) * a.x + 2 * t * (1 - t) * cx + t * t * b.x;
      var y = (1 - t) * (1 - t) * a.y + 2 * t * (1 - t) * cy + t * t * b.y;
      if (!map.from(x, y, f, at)) continue;
      points.push(at);
      if (idAt(at.lon, at.lat) === id) break;
    }
    return { points: points, end: points[points.length - 1] };
  }

  function way(proj) { return proj === map ? route.map : route.globe; }

  // Drawn in whole cells, with the ones beside it cleared so it stands apart
  // from the land it crosses.
  function drawRoute(proj) {
    var points = way(proj).points;
    if (!points.length) return;
    var f = proj.frame(), g = cells(proj), c = g.c, at = {}, path = {}, prev = null;
    var id = world.countries.indexOf(open);

    function cell(x, y) { return { i: Math.floor((x - g.ox) / c), j: Math.floor((y - g.oy) / c) }; }
    function inside(i, j) { return i >= 0 && j >= 0 && i < g.nx && j < g.ny; }
    function isOpen(i, j) {
      return proj.from(g.ox + (i + 0.5) * c, g.oy + (j + 0.5) * c, f, at) && idAt(at.lon, at.lat) === id;
    }
    function square(i, j, inset) {
      ctx.fillRect(g.ox + i * c + inset, g.oy + j * c + inset, c - inset * 2, c - inset * 2);
    }

    var eased = 1 - Math.pow(1 - line, 2), last = Math.floor((points.length - 1) * eased);
    for (var n = 0; n <= last; n++) {
      var p = proj.to(points[n].lon, points[n].lat, f);
      // Lift the pen behind the globe and across the edge of the map.
      if (p.seen && prev && prev.seen && Math.abs(p.x - prev.x) < size.w / 3) {
        var parts = Math.ceil(Math.hypot(p.x - prev.x, p.y - prev.y) / c * 2) || 1;
        for (var m = 0; m <= parts; m++) {
          var k = cell(prev.x + (p.x - prev.x) * m / parts, prev.y + (p.y - prev.y) * m / parts);
          if (inside(k.i, k.j) && !isOpen(k.i, k.j)) path[k.i + "," + k.j] = k;
        }
      }
      prev = p;
    }

    // Drop the elbows, so diagonals step cleanly from corner to corner.
    var list = Object.keys(path).map(function (key) { return path[key]; }).reduce(function (out, k) {
      var a = out[out.length - 2];
      if (a && Math.abs(a.i - k.i) === 1 && Math.abs(a.j - k.j) === 1) out.pop();
      out.push(k);
      return out;
    }, []);
    ctx.fillStyle = colors.bg;
    list.forEach(function (k) {
      for (var i = -1; i <= 1; i++) for (var j = -1; j <= 1; j++) {
        if (inside(k.i + i, k.j + j) && !isOpen(k.i + i, k.j + j)) square(k.i + i, k.j + j, 0);
      }
    });
    ctx.fillStyle = colors.text;
    list.forEach(function (k) { square(k.i, k.j, g.gap / 2); });

    // Lisbon: a small open square.
    var home = proj.to(LISBON.lon, LISBON.lat, f), h = cell(home.x, home.y);
    if (home.seen && inside(h.i, h.j)) {
      ctx.fillStyle = colors.bg; square(h.i, h.j, -c * 2);
      ctx.fillStyle = colors.text; square(h.i, h.j, -c);
      ctx.fillStyle = colors.bg; square(h.i, h.j, 0);
    }

    // Somewhere too small to see gets a solid one.
    var there = proj.to(open.lon, open.lat, f), e = cell(there.x, there.y);
    if (fill > 0 && there.seen && inside(e.i, e.j) && open.reach * RAD * (f.r || f.k) < c * 1.5) {
      ctx.fillStyle = colors.bg; square(e.i, e.j, -c * 2);
      ctx.fillStyle = colors.text; square(e.i, e.j, -c);
    }
  }

  // The open country's flag, in the corner, engraved in one colour. The
  // patterns are made by scripts/build_flags.py. It unrolls from the left.
  function drawFlag(proj) {
    var flag = flags && flags.flags[open.code];
    if (!flag || !fill) return;
    if (typeof flag === "string") flag = flags.flags[open.code] = flagShape(flag, flags.w, flags.h);
    // Whole device pixels per dot, or the fine lines blur.
    var dpr = canvas.width / size.w, c = Math.max(1, Math.round((size.w < 500 ? 0.67 : 1) * dpr)) / dpr;
    var w = flags.w * c, h = flags.h * c, wide = Math.ceil(flags.w * fill) * c, pad = globe.cell();
    if (!corner) corner = freeCorner(proj, w + pad, h + pad);
    var x0 = corner.right ? Math.floor((size.w - w - 1) * dpr) / dpr : 1;
    var y0 = corner.top ? 1 : Math.floor((size.h - h - 1) * dpr) / dpr;
    ctx.fillStyle = colors.bg;
    ctx.fillRect(x0 - pad, y0 - pad, wide + pad * 2, h + pad * 2);
    // Always dark on light, or black stripes would shine on the dark themes.
    var ink = colors.dark ? colors.bg : colors.text, paper = colors.dark ? colors.text : colors.bg;
    ctx.save();
    ctx.beginPath(); ctx.rect(x0, y0, wide, h); ctx.clip();
    ctx.fillStyle = paper;
    ctx.fillRect(x0, y0, wide, h);
    ctx.translate(x0, y0); ctx.scale(c, c);
    ctx.fillStyle = ink;
    ctx.fill(flag);
    ctx.restore();
    ctx.strokeStyle = colors.text; ctx.lineWidth = 1;
    ctx.strokeRect(x0 - 0.5, y0 - 0.5, wide + 1, h + 1);
  }

  // The first corner that doesn't hide the route or the name, judged from where
  // the globe is heading rather than where it is.
  function freeCorner(proj, w, h) {
    var now = cam;
    cam = { lon: aim.lon, lat: aim.lat, zoom: aim.zoom };
    var f = proj.frame(), there = proj.to(open.lon, open.lat, f);
    var busy = way(proj).points.concat(LISBON).map(function (p) { return proj.to(p.lon, p.lat, f); })
      .filter(function (p) { return p.seen; });
    for (var i = 0; i <= open.name.length + 2; i++) busy.push({ x: there.x + 14 + i * colors.ch, y: there.y - 24 });
    cam = now;
    return [{}, { right: true }, { right: true, top: true }, { top: true }].map(function (c) {
      c.hits = busy.filter(function (p) {
        return p.x >= 0 && p.y >= 0 && p.x <= size.w && p.y <= size.h &&
          (c.right ? p.x > size.w - w : p.x < w) && (c.top ? p.y < h : p.y > size.h - h);
      }).length;
      return c;
    }).reduce(function (best, c) { return c.hits < best.hits ? c : best; });
  }

  // One bit per dot, as a single shape. Runs of dots become one bar.
  function flagShape(data, w, h) {
    var bytes = atob(data), shape = new Path2D();
    function on(i) { return bytes.charCodeAt(i >> 3) >> (7 - i % 8) & 1; }
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var from = x;
      while (x < w && on(y * w + x)) x++;
      if (x > from) shape.rect(from, y, x - from, 1);
    }
    return shape;
  }

  function drawLabel(proj, k, text, solid) {
    var p = proj.to(k.lon, k.lat, proj.frame());
    if (!p.seen || p.x < 0 || p.y < 0 || p.x > size.w || p.y > size.h) return;
    var lh = colors.lh + 2, w = ctx.measureText(text).width + 8;
    var dpr = canvas.width / size.w;
    function snap(v) { return Math.round(v * dpr) / dpr; }
    var x = snap(Math.max(0, Math.min(size.w - w, p.x + 14)));
    var y = snap(p.y - lh - 14);
    // Sit below instead if the route passes where the name would go.
    var f = proj.frame(), crossed = k === open && way(proj).points.some(function (at) {
      var q = proj.to(at.lon, at.lat, f);
      return q.seen && q.x > x - 8 && q.x < x + w + 8 && q.y > y - 8 && q.y < y + lh + 8;
    });
    if (crossed) y = snap(Math.min(size.h - lh, p.y + 14));
    if (y < 0) y = snap(Math.min(size.h - lh, p.y + 14));
    ctx.fillStyle = colors.bg;
    ctx.fillRect(x - 2, y - 2, w + 4, lh + 4);
    ctx.fillStyle = colors.text;
    if (solid) {
      ctx.fillRect(x, y, w, lh);
      ctx.fillStyle = colors.bg;
    } else {
      ctx.strokeStyle = colors.text; ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, lh - 1);
    }
    ctx.fillText(text, x + 4, y + lh / 2 + 0.5);
  }

  function draw() {
    ctx.clearRect(0, 0, size.w, size.h);
    if (mix === 0) drawLand(globe);
    else if (mix === 1) drawLand(map);
    else {
      drawLand(globe, function (n) { return n >= mix; });
      drawLand(map, function (n) { return n < mix; });
      return;
    }
    var proj = mix ? map : globe;
    if (open) {
      drawRoute(proj);
      drawFlag(proj);
      drawLabel(proj, open, open.name, true);
    }
    if (hover && hover !== open) drawLabel(proj, hover, hover.name, !!hover.row);
  }

  // ── Motion ──
  // Runs only while something is moving, then stops completely.

  var DRIFT = 0.004;   // degrees a millisecond: once round in a minute and a half

  function wake() {
    if (dirty || !world) return;
    dirty = true;
    requestAnimationFrame(frame);
  }

  function turn(from, to) { return ((to - from + 540) % 360 + 360) % 360 - 180; }

  function frame(now) {
    var dt = last ? Math.min(60, now - last) : 16, moving = false;
    var jump = still.matches, drift = idle && !over && !jump && view === "globe";
    if (drift) { aim.lon += DRIFT * dt; cam.lon += DRIFT * dt; }
    if (!born) born = now;
    if (age < Fill.ALL) { age = now - born; moving = true; }
    if (spin) {
      var turned = Math.min(1, (now - born) / 2600);
      cam.lon = aim.lon - 230 * Math.pow(1 - turned, 4);
      if (turned === 1) spin = null;
      moving = true;
    }

    if (glide) {
      if (jump || !Globe.coast(cam, glide, dt)) glide = null;
      aim.lon = cam.lon; aim.lat = cam.lat;
    }
    // Each move ends at a set time. Easing in forever would leave the grid
    // shimmering long after the globe looks still.
    if (trip) {
      trip.t = jump ? 1 : Math.min(1, trip.t + dt / trip.ms);
      var k = 1 - Math.pow(1 - trip.t, 3), zoom = trip.zoom + (aim.zoom - trip.zoom) * k;
      cam.lon = trip.lon + trip.dLon * k; cam.lat = trip.lat + trip.dLat * k;
      // On a long one, pull back on the way and close in on arrival.
      cam.zoom = zoom - (zoom - 1) * trip.back * Math.sin(Math.PI * k);
      if (trip.t === 1) { cam.lon = aim.lon; cam.zoom = aim.zoom; trip = null; }
      moving = true;
    }
    if (glide) moving = true;

    var goal = view === "map" ? 1 : 0;
    if (mix !== goal) {
      mix = jump ? goal : goal ? Math.min(1, mix + dt / 420) : Math.max(0, mix - dt / 420);
      if (mix !== goal) moving = true;
    }
    if (open && fill < 1) {
      if (jump) line = fill = 1;
      else if (trip && trip.t < 0.6) line = 0;      // the route waits for the globe
      else if (line < 1) line = Math.min(1, line + dt / (300 + route.w * 250));
      else fill = Math.min(1, fill + dt / 350);
      moving = true;
    }

    draw();
    dirty = false;
    last = moving || drift ? now : 0;
    if (moving || drift) wake();
  }

  // ── What's highlighted ──

  function setLevels(chosen) {
    level = world.countries.map(function (k) {
      if (!k) return 0;
      if (!k.row) return 1;
      return chosen ? (chosen(k) ? 3 : 4) : 2;
    });
  }

  function look(to) {
    spin = null; glide = null;
    aim = { lon: to.lon, lat: Math.max(-70, Math.min(70, to.lat)), zoom: to.zoom };
    var dLon = turn(cam.lon, aim.lon), dLat = aim.lat - cam.lat, far = Math.hypot(dLon, dLat);
    trip = {
      t: 0, ms: 450 + Math.min(650, far * 8), lon: cam.lon, lat: cam.lat, zoom: cam.zoom,
      dLon: dLon, dLat: dLat, back: Math.max(0, Math.min(1, (far - 30) / 50))
    };
  }

  function pressContinent(name) {
    document.querySelectorAll(".js-continent").forEach(function (tr) {
      var on = tr.dataset.continent === name;
      tr.classList.toggle("is-current", on);
      tr.querySelector("button").setAttribute("aria-pressed", String(on));
    });
  }

  function select(k) {
    idle = false;
    pressContinent(null);
    open = k; hover = null; corner = null;
    route = k && plan(k); line = k && !route.w ? 1 : 0; fill = 0;
    setLevels(k && function (other) { return other === k; });
    // Close enough to see its shape, far enough to see where it is.
    if (k) look({ lon: k.lon, lat: k.lat, zoom: Math.max(1, Math.min(2, 0.42 / Math.sin(Math.min(80, k.reach + 2) * RAD))) });
    else look({ lon: aim.lon, lat: aim.lat, zoom: 1 });
    wake();
  }

  function selectContinent(name) {
    idle = false;
    var opened = document.querySelector(".xrow.is-open .xrow__toggle");
    if (opened) opened.click();
    pressContinent(name);
    setLevels(name && function (k) { return k.row.dataset.continent === name; });
    if (name) look(CONTINENTS[name]); else look({ lon: aim.lon, lat: aim.lat, zoom: 1 });
    wake();
  }

  function byRow(row) {
    return world.countries.find(function (k) { return k && k.row === row; }) || null;
  }

  // ── Pointer ──

  function pick(e) {
    var r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    var proj = view === "map" ? map : globe, f = proj.frame(), at = {}, best = null, near = 12;
    // Small places get a generous target.
    world.countries.forEach(function (k) {
      if (!k || !k.row || k.reach > 1.5) return;
      var p = proj.to(k.lon, k.lat, f), d = Math.hypot(p.x - x, p.y - y);
      if (p.seen && d < near) { near = d; best = k; }
    });
    if (best) return best;
    return proj.from(x, y, f, at) ? world.countries[idAt(at.lon, at.lat)] : null;
  }

  var drag = null, twice = Globe.twice();

  canvas.addEventListener("pointerdown", function (e) {
    if (!world || e.button || !e.isPrimary) return;
    drag = { x: e.clientX, y: e.clientY, moved: 0, flick: new Globe.Flick() };
    glide = null;
    canvas.setPointerCapture(e.pointerId);
  });

  // Dragging the globe shouldn't select the text around it.
  canvas.addEventListener("mousedown", function (e) { e.preventDefault(); });

  canvas.addEventListener("pointermove", function (e) {
    if (!world || !e.isPrimary) return;
    if (!drag) {
      if (e.pointerType === "touch") return;
      over = true;
      var k = pick(e);
      canvas.style.cursor = k && k.row ? "pointer" : view === "globe" ? "grab" : "default";
      if (k !== hover) { hover = k; wake(); }
      return;
    }
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag.moved += Math.abs(dx) + Math.abs(dy);
    drag.x = e.clientX; drag.y = e.clientY;
    if (view === "map" || drag.moved < 4) return;
    var per = 1 / (globe.frame().r * RAD);
    spin = null; glide = null; hover = null; idle = false; trip = null;
    canvas.style.cursor = "grabbing";
    cam.lon -= dx * per; cam.lat = Math.max(-80, Math.min(80, cam.lat + dy * per));
    aim.lon = cam.lon; aim.lat = cam.lat; aim.zoom = cam.zoom;
    drag.flick.add(e.timeStamp, cam.lon, cam.lat);
    wake();
  });

  canvas.addEventListener("pointerup", function (e) {
    if (!drag || !e.isPrimary) return;
    var d = drag; drag = null;
    canvas.style.cursor = "";
    if (d.moved < 6) {
      // The first tap may have opened a country, so this closes it again.
      if (twice(e) && view === "globe") { selectContinent(null); look(START); hover = null; return; }
      var k = pick(e);
      if (k && k.row) showRow(k.row);
      else if (open) showRow(open.row);
      else if (e.pointerType === "touch") { hover = k; wake(); }
    } else if (view === "globe") {
      var v = d.flick.speed(e.timeStamp);
      if (v.lon || v.lat) { glide = v; wake(); }
    }
  });

  canvas.addEventListener("pointercancel", function () { drag = null; });
  canvas.addEventListener("pointerleave", function () {
    over = false;
    if (!drag) { hover = null; wake(); }
  });

  // A click anywhere else on the page closes the open country too. Not a "click"
  // listener: iPhones don't send those for plain text and empty space.
  var press = null;
  document.addEventListener("pointerdown", function (e) {
    var free = open && e.isPrimary && !e.button && e.clientX < document.documentElement.clientWidth &&
      !e.target.closest("a, button, input, tr.xrow, .js-continent, .js-world canvas");
    press = free ? { x: e.clientX, y: e.clientY } : null;
  });
  document.addEventListener("pointerup", function (e) {
    var p = press; press = null;
    if (p && open && Math.hypot(e.clientX - p.x, e.clientY - p.y) < 6) open.row.querySelector(".xrow__toggle").click();
  });
  document.addEventListener("pointercancel", function () { press = null; });

  // Opening the row does the rest: it reports back through rowtoggle.
  function showRow(row) {
    if (row.hidden) return;
    var btn = row.querySelector(".xrow__toggle");
    btn.click();
    btn.focus({ preventScroll: true });   // so the arrow keys carry on from here
    if (row.classList.contains("is-open")) row.scrollIntoView({ block: "nearest" });
  }

  // ── Wiring ──

  function resize() {
    var w = canvas.clientWidth, h = canvas.clientHeight, dpr = Math.min(3, window.devicePixelRatio || 1);
    size = { w: w, h: h }; corner = null;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
    restyle();
  }

  function luma(rgb) {
    var v = rgb.match(/[\d.]+/g).map(Number);
    return v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11;
  }

  function restyle() {
    var cs = getComputedStyle(document.body);
    colors.bg = cs.backgroundColor; colors.text = cs.color;
    colors.dark = luma(colors.text) > luma(colors.bg);
    colors.lh = parseFloat(cs.lineHeight);
    ctx.font = cs.fontSize + " " + cs.fontFamily;
    ctx.textBaseline = "middle";
    colors.ch = ctx.measureText("0").width;
    paintFlags();
    wake();
  }

  // The small flags in the table (scripts/build_flags.py), dark on light like the
  // big one. The picture has a row for each, in three sizes side by side.
  function paintFlags() {
    if (!small) return;
    var k = Math.min(3, Math.max(1, Math.round(window.devicePixelRatio || 1))), w = 16 * k, h = 12 * k;
    var ink = (colors.dark ? colors.bg : colors.text).match(/[\d.]+/g).map(Number);
    var paper = (colors.dark ? colors.text : colors.bg).match(/[\d.]+/g).map(Number);
    document.querySelectorAll(".flag").forEach(function (cv) {
      cv.width = w; cv.height = h;
      var g = cv.getContext("2d");
      g.drawImage(small, 8 * k * (k - 1), cv.dataset.i * 36, w, h, 0, 0, w, h);
      var px = g.getImageData(0, 0, w, h), d = px.data;
      for (var i = 0; i < d.length; i += 4) {
        for (var n = 0, v = d[i] / 255; n < 3; n++) d[i + n] = ink[n] + (paper[n] - ink[n]) * v;
      }
      g.putImageData(px, 0, 0);
    });
  }

  var sheet = new Image();
  sheet.onload = function () { small = sheet; restyle(); };
  sheet.src = box.dataset.flags;

  function setView(name) {
    view = name; hover = null; glide = null; corner = null;
    box.querySelectorAll("[data-view]").forEach(function (b) {
      b.setAttribute("aria-checked", String(b.dataset.view === name));
    });
    box.classList.toggle("is-map", name === "map");
    wake();
  }

  box.querySelectorAll("[data-view]").forEach(function (b) {
    b.addEventListener("click", function () { setView(b.dataset.view); });
  });

  // The page works without them, so they load on their own.
  fetch("/data/flags.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (raw) {
      flags = raw;
      wake();
    })
    .catch(function () {});

  fetch("/data/world.json")
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (raw) {
      world = decode(raw);
      setLevels(null);
      new ResizeObserver(resize).observe(canvas);
      new MutationObserver(restyle).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });

      document.addEventListener("rowtoggle", function (e) {
        select(e.detail.open ? byRow(e.target) : null);
      });
      document.querySelectorAll(".js-continent").forEach(function (tr) {
        tr.addEventListener("click", function () {
          selectContinent(tr.classList.contains("is-current") ? null : tr.dataset.continent);
        });
      });

      resize();
      var opened = document.querySelector(".xrow.is-open");
      if (opened) select(byRow(opened));
      else { idle = true; spin = Fill.on || null; }
    })
    // Without the data there's nothing to draw. The table says it all anyway.
    .catch(function () { box.hidden = true; });
})();
