// The picture on the Contact page: the raven Manet drew for Poe's poem, in cells
// like the globe's. They're smaller at its edges and where his brush ran dry.

(function () {
  "use strict";

  var canvas = document.querySelector(".js-raven");
  if (!canvas) return;
  var ctx = canvas.getContext("2d"), wide = matchMedia("(min-width: 1100px)"), bird = null;
  var ACROSS = 140, LEAST = 3, MOST = 6;      // cells from wing to wing, and how large one can be

  function draw() {
    var w = canvas.clientWidth, dpr = Math.min(3, window.devicePixelRatio || 1);
    if (!bird || !w) return;
    // A cell is a whole number of device pixels, so it stays crisp.
    var size = Math.max(LEAST, Math.min(MOST, w / ACROSS)), cell = Math.round(size * dpr), gap = Math.max(1, Math.round((size > 3.5 ? 1 : 0.6) * dpr));
    var nx = Math.min(ACROSS, Math.floor(w * dpr / cell)), k = bird.w / nx, ny = Math.ceil(bird.h / k);
    // Beside the text it starts level with it. Above it, it's in the middle.
    canvas.style.height = wide.matches ? ny * cell / dpr + "px" : "";
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(canvas.clientHeight * dpr);
    var left = wide.matches ? 0 : (canvas.width - nx * cell) >> 1, top = wide.matches ? 0 : (canvas.height - ny * cell) >> 1;
    ctx.fillStyle = getComputedStyle(canvas).color;
    for (var y = 0; y < ny; y++) for (var x = 0; x < nx; x++) {
      var sum = 0, n = 0;
      for (var j = Math.floor(y * k); j < Math.min(bird.h, Math.floor((y + 1) * k)); j++) {
        for (var i = Math.floor(x * k); i < Math.floor((x + 1) * k); i++) { sum += bird.d[(j * bird.w + i) * 4]; n++; }
      }
      var full = n ? sum / n / 255 : 0;
      if (full < 0.12) continue;
      var side = Math.max(Math.ceil(dpr), Math.round((cell - gap) * Math.sqrt(full))), edge = (cell - side) >> 1;
      ctx.fillRect(left + x * cell + edge, top + y * cell + edge, side, side);
    }
  }

  new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", draw);

  var img = new Image();
  img.onload = function () {
    var cv = document.createElement("canvas"), c = cv.getContext("2d");
    cv.width = img.naturalWidth; cv.height = img.naturalHeight;
    c.drawImage(img, 0, 0);
    bird = { w: cv.width, h: cv.height, d: c.getImageData(0, 0, cv.width, cv.height).data };
    draw();
  };
  img.src = canvas.dataset.raven;
})();
