// The picture on the About page: the wolf cross and the family arms, engraved in one
// colour by scripts/cross.py and crest.py. Black ink on white paper, cut out along
// their edge, here in the theme's colours.

(function () {
  "use strict";

  var arms = document.querySelector(".js-arms");
  if (!arms) return;
  var shown = false;
  var plates = [].map.call(arms.children, function (cv) { return { cv: cv, img: null }; });

  function rgb(colour) { return colour.match(/[\d.]+/g).map(Number); }
  function luma(v) { return v[0] * 0.3 + v[1] * 0.59 + v[2] * 0.11; }
  function ready(p) { return !!p.img && p.img.naturalWidth > 0; }

  function paint() {
    if (!plates.every(ready)) return;
    // Always dark on light, or a dark theme would show a negative.
    var cs = getComputedStyle(document.body), a = rgb(cs.color), b = rgb(cs.backgroundColor), dark = luma(a) > luma(b);
    var ink = dark ? b : a, paper = dark ? a : b;
    plates.forEach(function (p) {
      var g = p.cv.getContext("2d"), w = p.cv.width = p.img.naturalWidth, h = p.cv.height = p.img.naturalHeight;
      g.drawImage(p.img, 0, 0);
      var px = g.getImageData(0, 0, w, h), d = px.data;
      for (var i = 0; i < d.length; i += 4) {
        for (var j = 0, k = d[i] / 255; j < 3; j++) d[i + j] = ink[j] + (paper[j] - ink[j]) * k;
      }
      g.putImageData(px, 0, 0);
    });
    if (!shown) Fill.uncover(arms.parentNode, arms, Promise.resolve());
    shown = true;
  }

  // The finer of the two whose dots are a whole number of this screen's pixels.
  function load() {
    var real = parseFloat(getComputedStyle(arms).getPropertyValue("--tall")) * (window.devicePixelRatio || 1);
    var size = real % 480 && real % 360 === 0 ? "medium" : "fine";
    plates.forEach(function (p) {
      var src = p.cv.dataset[size];
      if (p.img && p.img.getAttribute("src") === src) return;
      p.img = new Image();
      p.img.onload = paint;
      p.img.src = src;
    });
  }

  new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  window.addEventListener("resize", load);
  load();
})();
