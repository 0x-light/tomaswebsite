// Temporary: a switch to compare the site with and without entrance animations.
// With them, the picture on every page appears a cell at a time, from left to right,
// each growing from a dot. Pictures made of cells ask how far in each one is. The
// engravings lie under a sheet of paper, with the cells cut out of it.

(function () {
  "use strict";

  var SWEEP = 552, SCATTER = 160, GROW = 300, ALL = SWEEP + SCATTER + GROW;      // milliseconds
  var chosen = false;
  try { chosen = sessionStorage.getItem("entrance") === "on"; } catch (_e) {}
  var on = chosen && !matchMedia("(prefers-reduced-motion: reduce)").matches;

  var button = document.createElement("button");
  button.type = "button";
  button.className = "chip switch";
  button.innerHTML = '<span class="chip__label">Animation ' + (chosen ? "on" : "off") + "</span>";
  button.addEventListener("click", function () {
    try { sessionStorage.setItem("entrance", chosen ? "off" : "on"); } catch (_e) {}
    location.replace(location.pathname);
  });
  document.body.append(button);

  function noise(x, y) {
    var n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return n - Math.floor(n);
  }

  // How large a cell is after t milliseconds, from 0 to 1. `across` is how far along the
  // picture it is, also from 0 to 1, and `luck` is its noise.
  function at(t, across, luck) {
    if (!on || t >= ALL) return 1;
    var k = Math.max(0, Math.min(1, (t - across * SWEEP - luck * SCATTER) / GROW));
    return 1 - Math.pow(1 - k, 3);
  }

  // Lays the sheet over the part of `el` you can see, and cuts it away once `ready`
  // (a promise) is. `box` is what holds the sheet, and `pace` how much faster it goes.
  var stop = null;
  function uncover(box, el, ready, pace) {
    if (stop) stop();
    if (!on) return;
    var dpr = Math.min(3, window.devicePixelRatio || 1), r = el.getBoundingClientRect(), b = box.getBoundingClientRect();
    var left = Math.floor(Math.max(0, r.left) * dpr), top = Math.floor(Math.max(0, r.top) * dpr);
    var w = Math.ceil(Math.min(window.innerWidth, r.right) * dpr) - left, h = Math.ceil(Math.min(window.innerHeight, r.bottom) * dpr) - top;
    if (w <= 0 || h <= 0) return;

    var sheet = document.createElement("canvas"), ctx = sheet.getContext("2d");
    var cell = Math.round(4 * dpr), nx = Math.ceil(w / cell), ny = Math.ceil(h / cell), cut = new Uint8Array(nx * ny), from = 0;
    sheet.className = "sheet";
    sheet.width = w; sheet.height = h;
    sheet.style.cssText = "left:" + (left / dpr - b.left) + "px;top:" + (top / dpr - b.top) + "px;width:" + w / dpr + "px;height:" + h / dpr + "px";
    ctx.fillStyle = getComputedStyle(document.body).backgroundColor;
    ctx.fillRect(0, 0, w, h);
    box.append(sheet);

    function done() {
      sheet.remove();
      window.removeEventListener("resize", done);
      theme.disconnect();
      stop = null;
    }
    // It's cut to this window and this theme's paper.
    var theme = new MutationObserver(done);
    theme.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    window.addEventListener("resize", done);
    stop = done;

    function frame(now) {
      if (stop !== done) return;
      if (!from) from = now;
      var t = (now - from) * (pace || 1);
      if (t >= ALL) return done();
      for (var i = 0; i < nx; i++) {
        if (t < i / nx * SWEEP) break;
        for (var j = 0; j < ny; j++) {
          var side = Math.round(cell * at(t, i / nx, noise(i, j)));
          if (side === cut[j * nx + i]) continue;
          cut[j * nx + i] = side;
          ctx.clearRect(i * cell + ((cell - side) >> 1), j * cell + ((cell - side) >> 1), side, side);
        }
      }
      requestAnimationFrame(frame);
    }
    ready.then(function () { requestAnimationFrame(frame); });
  }

  window.Fill = { on: on, ALL: ALL, at: at, noise: noise, uncover: uncover };
})();
