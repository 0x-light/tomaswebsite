// What the globes on / and /travels share: the map data, a fast way to draw a
// grid of cells, and the physics of a flick.

(function () {
  "use strict";

  // ── Data ──
  // data/world.json holds the country at each quarter degree, made by build_world.py.

  function decode(raw) {
    var grid = new Uint8Array(raw.w * raw.h), at = 0, i = 0;
    var alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", value = {};
    for (var a = 0; a < 64; a++) value[alphabet[a]] = a;
    function next() {
      var n = 0, shift = 0, v;
      do { v = value[raw.runs[i++]]; n |= (v & 31) << shift; shift += 5; } while (v & 32);
      return n;
    }
    while (i < raw.runs.length) {
      var id = next(), run = next();
      grid.fill(id, at, at + run);
      at += run;
    }
    return { w: raw.w, h: raw.h, grid: grid };
  }

  function idAt(world, lon, lat) {
    var x = Math.floor((lon + 180) / 360 * world.w) % world.w;
    if (x < 0) x += world.w;
    var y = Math.min(world.h - 1, Math.max(0, Math.floor((90 - lat) / 180 * world.h)));
    return world.grid[y * world.w + x];
  }

  // The same for a point on the globe as seen from `lon`: `x` across, `z` towards
  // the middle meridian, `up` the sine of the latitude. It runs some eighty
  // thousand times a frame, so it looks rows up and estimates the angle, to
  // within a fiftieth of a degree.
  var FINE = 8192;

  function seenFrom(world, lon) {
    var w = world.w, grid = world.grid, per = w / (2 * Math.PI), start = (((lon + 180) / 360 * w) % w + w) % w;
    if (!world.rows) {
      world.rows = new Int32Array(FINE * 2 + 1);
      for (var i = 0; i <= FINE * 2; i++) {
        var lat = Math.asin(i / FINE - 1) / Math.PI * 180;
        world.rows[i] = Math.min(world.h - 1, Math.floor((90 - lat) / 180 * world.h)) * w;
      }
    }
    var rows = world.rows;
    return function (x, z, up) {
      var ax = x < 0 ? -x : x, az = z < 0 ? -z : z, big = ax > az ? ax : az, q = big ? (ax > az ? az : ax) / big : 0, s = q * q;
      var a = ((-0.0464964749 * s + 0.15931422) * s - 0.327622764) * s * q + q;
      if (ax > az) a = Math.PI / 2 - a;
      if (z < 0) a = Math.PI - a;
      var col = start + (x < 0 ? -a : a) * per;
      col = col < 0 ? col + w : col >= w ? col - w : col;
      return grid[rows[((up + 1) * FINE + 0.5) | 0] + (col | 0)];
    };
  }

  // ── Cells ──
  // Drawing twenty thousand squares one by one is slow. Instead each cell is one
  // pixel of a tiny picture, blown up, and a mask cuts the gaps between them.
  //
  // At rest a cell is on or off, judged by its middle. While the globe turns
  // it's judged by four points, so it fades as a coast passes under it. Without
  // that, coasts jump a whole cell at a time.

  var POINTS = [[0.5, 0.5], [0.375, 0.125], [0.875, 0.375], [0.625, 0.875], [0.125, 0.625]];

  function Cells(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.tiny = document.createElement("canvas");
    this.big = document.createElement("canvas");
    this.key = "";
  }

  // The grid for a canvas of w by h, in whole device pixels so edges stay sharp.
  Cells.prototype.grid = function (w, h, cell) {
    var dpr = this.canvas.width / w, c = Math.max(1, Math.round(cell * dpr)) / dpr;
    var nx = Math.floor(w / c), ny = Math.floor(h / c);
    return {
      c: c, nx: nx, ny: ny, dpr: dpr, gap: cell > 3 ? 1 : 0.6, dot: cell > 3 ? 1.5 : 1,
      ox: Math.round((w - nx * c) / 2 * dpr) / dpr, oy: Math.round((h - ny * c) / 2 * dpr) / dpr
    };
  };

  Cells.prototype.begin = function (g) {
    var n = g.nx * g.ny, key = [g.nx, g.ny, g.c, g.dpr].join();
    if (key !== this.key) {
      this.key = key;
      this.dots = new Float32Array(n); this.squares = new Float32Array(n); this.solid = new Float32Array(n);
      this.tiny.width = g.nx; this.tiny.height = g.ny;
      this.image = this.tiny.getContext("2d").createImageData(g.nx, g.ny);
      var px = Math.round(g.c * g.dpr), gap = px > 2 ? Math.max(1, Math.round(g.gap * g.dpr)) : 0;
      var dot = Math.max(1, Math.round(g.dot * g.dpr));
      if ((px - dot) % 2) dot++;
      this.px = px;
      this.big.width = g.nx * px; this.big.height = g.ny * px;
      this.squareMask = mask(px, gap >> 1, px - gap, this.big);
      this.dotMask = mask(px, (px - dot) / 2, dot, this.big);
    } else {
      this.dots.fill(0); this.squares.fill(0); this.solid.fill(0);
    }
  };

  function mask(px, at, side, size) {
    var tile = document.createElement("canvas"), out = document.createElement("canvas");
    tile.width = tile.height = px;
    tile.getContext("2d").fillRect(at, at, side, side);
    out.width = size.width; out.height = size.height;
    var o = out.getContext("2d");
    o.fillStyle = o.createPattern(tile, "repeat");
    o.fillRect(0, 0, out.width, out.height);
    return out;
  }

  // Adds the three kinds of cell to the canvas in one colour.
  Cells.prototype.end = function (g, colour) {
    var rgb = colour.match(/[\d.]+/g).map(Number), rgba = rgb[0] | rgb[1] << 8 | rgb[2] << 16, self = this, ctx = this.ctx, big = this.big.getContext("2d");
    var x = Math.round(g.ox * g.dpr), y = Math.round(g.oy * g.dpr), w = this.big.width, h = this.big.height;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = big.imageSmoothingEnabled = false;
    [[this.dots, this.dotMask], [this.squares, this.squareMask], [this.solid, null]].forEach(function (layer) {
      var ink = layer[0], d = new Uint32Array(self.image.data.buffer), any = false;
      for (var n = 0; n < ink.length; n++) {
        var a = ink[n];
        d[n] = rgba | (a >= 1 ? 255 : a * 255 + 0.5) << 24;
        if (a) any = true;
      }
      if (!any) return;
      self.tiny.getContext("2d").putImageData(self.image, 0, 0);
      if (!layer[1]) { ctx.drawImage(self.tiny, x, y, w, h); return; }
      big.globalCompositeOperation = "copy";
      big.drawImage(self.tiny, 0, 0, w, h);
      big.globalCompositeOperation = "destination-in";
      big.drawImage(layer[1], 0, 0);
      ctx.drawImage(self.big, x, y);
    });
    ctx.restore();
  };

  // ── Flicks ──
  // Speed is taken over the last tenth of a second: single moves are too jumpy.

  var MOST = 0.3;      // degrees a millisecond, so a hard flick can't go round and round

  function Flick() { this.trail = []; }
  Flick.prototype.add = function (t, lon, lat) {
    this.trail.push([t, lon, lat]);
    while (this.trail.length > 2 && t - this.trail[0][0] > 100) this.trail.shift();
  };
  Flick.prototype.speed = function (t) {
    var a = this.trail[0], b = this.trail[this.trail.length - 1];
    if (!a || t - b[0] > 60 || b[0] === a[0]) return { lon: 0, lat: 0 };
    var dt = Math.max(16, b[0] - a[0]);
    function cap(v) { return Math.max(-MOST, Math.min(MOST, v)); }
    return { lon: cap((b[1] - a[1]) / dt), lat: cap((b[2] - a[2]) / dt) };
  };

  // Moves `cam` on by dt and slows `v` down. True while it's still going.
  function coast(cam, v, dt) {
    var keep = Math.exp(-dt / 420), far = 420 * (1 - keep);
    cam.lon += v.lon * far;
    cam.lat = Math.max(-80, Math.min(80, cam.lat + v.lat * far));
    v.lon *= keep; v.lat *= keep;
    return Math.hypot(v.lon, v.lat) > 0.0006;
  }

  // ── Double taps ──
  // Not "dblclick": iPhones don't reliably send it. Give it each tap, and it
  // says whether that was the second of two.

  function twice() {
    var one = null;
    return function (e) {
      var two = one && e.timeStamp - one.t < 350 && Math.hypot(e.clientX - one.x, e.clientY - one.y) < 30;
      one = two ? null : { t: e.timeStamp, x: e.clientX, y: e.clientY };
      return !!two;
    };
  }

  window.Globe = { decode: decode, idAt: idAt, seenFrom: seenFrom, Cells: Cells, POINTS: POINTS, Flick: Flick, coast: coast, twice: twice };
})();
