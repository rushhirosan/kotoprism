/* 固定SVGテンプレート。AI出力はここに一切渡さない（感情/アイコンはコードで検証した固定値のみ）。 */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var INK = "#1f2430";

  var EMOTIONS = {
    neutral: "平常", curious: "興味", confused: "困惑",
    happy: "喜び", concerned: "心配", focused: "集中"
  };
  var ACTIONS = {
    think: "考える", ask: "質問する", create: "作る",
    share: "共有する", wait: "待つ", other: "その他"
  };

  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  // 形状ごとの顔位置と頂点
  var SHAPES = {
    "circle": { ey: 46, my: 66, top: 12 },
    "rounded-square": { ey: 44, my: 64, top: 14 },
    "triangle": { ey: 58, my: 74, top: 10 },
    "capsule": { ey: 44, my: 64, top: 8 }
  };

  function body(g, shape, color) {
    var a = { fill: color, stroke: INK, "stroke-width": 3, "stroke-linejoin": "round" };
    if (shape === "circle") el("circle", Object.assign({ cx: 50, cy: 52, r: 40 }, a), g);
    else if (shape === "rounded-square") el("rect", Object.assign({ x: 12, y: 14, width: 76, height: 76, rx: 20 }, a), g);
    else if (shape === "triangle") el("path", Object.assign({ d: "M50 10 L90 84 Q92 90 84 90 L16 90 Q8 90 10 84 Z" }, a), g);
    else el("rect", Object.assign({ x: 22, y: 8, width: 56, height: 86, rx: 28 }, a), g);
  }

  // 小物: 形状×小物の組合せで色なしでも16人を識別できる
  function accessory(g, kind, top) {
    var y = top - 8, a = { fill: INK };
    if (kind === "dot") {
      el("line", { x1: 50, y1: top, x2: 50, y2: y, stroke: INK, "stroke-width": 3 }, g);
      el("circle", { cx: 50, cy: y - 3, r: 6, fill: INK }, g);
    } else if (kind === "stripe") {
      [38, 50, 62].forEach(function (x) {
        el("line", { x1: x, y1: top + 1, x2: x, y2: y - 4, stroke: INK, "stroke-width": 4, "stroke-linecap": "round" }, g);
      });
    } else if (kind === "star") {
      var pts = [], cx = 50, cy = y - 2, i;
      for (i = 0; i < 10; i++) {
        var r = i % 2 ? 4.5 : 10, t = -Math.PI / 2 + i * Math.PI / 5;
        pts.push((cx + r * Math.cos(t)).toFixed(1) + "," + (cy + r * Math.sin(t)).toFixed(1));
      }
      el("polygon", Object.assign({ points: pts.join(" ") }, a), g);
    } else {
      el("circle", { cx: 50, cy: y - 3, r: 7, fill: "none", stroke: INK, "stroke-width": 4 }, g);
    }
  }

  function face(g, emotion, ey, my) {
    var s = { stroke: INK, "stroke-width": 3, "stroke-linecap": "round", fill: "none" };
    var L = 36, R = 64;
    function dots(r, dyL, dyR) {
      el("circle", { cx: L, cy: ey + (dyL || 0), r: r, fill: INK }, g);
      el("circle", { cx: R, cy: ey + (dyR || 0), r: r, fill: INK }, g);
    }
    switch (emotion) {
      case "curious":
        dots(5);
        el("circle", { cx: 50, cy: my, r: 4, fill: INK }, g);
        break;
      case "confused":
        dots(3.5, -2, 3);
        el("path", Object.assign({ d: "M40 " + my + " q5 -5 10 0 t10 0" }, s), g);
        break;
      case "happy":
        el("path", Object.assign({ d: "M31 " + (ey + 3) + " q5 -8 10 0 M59 " + (ey + 3) + " q5 -8 10 0" }, s), g);
        el("path", Object.assign({ d: "M38 " + (my - 2) + " q12 12 24 0" }, s), g);
        break;
      case "concerned":
        dots(3.5, 0, 0);
        el("path", Object.assign({ d: "M30 " + (ey - 8) + " l12 -4 M70 " + (ey - 8) + " l-12 -4" }, s), g);
        el("path", Object.assign({ d: "M40 " + (my + 3) + " q10 -9 20 0" }, s), g);
        break;
      case "focused":
        el("line", Object.assign({ x1: L - 5, y1: ey, x2: L + 5, y2: ey }, s), g);
        el("line", Object.assign({ x1: R - 5, y1: ey, x2: R + 5, y2: ey }, s), g);
        el("line", Object.assign({ x1: 44, y1: my, x2: 56, y2: my }, s), g);
        break;
      default: // neutral
        dots(3.5);
        el("line", Object.assign({ x1: 42, y1: my, x2: 58, y2: my }, s), g);
    }
  }

  function avatar(persona, emotion, size) {
    if (!EMOTIONS[emotion]) emotion = "neutral";
    var sh = SHAPES[persona.avatar.shape] || SHAPES.circle;
    var svg = el("svg", { viewBox: "0 -6 100 104", width: size || 80, height: size || 80, role: "img",
      "aria-label": persona.display_name + "（" + EMOTIONS[emotion] + "）", focusable: "false" });
    var g = el("g", { "class": "avatar-body" }, svg);
    body(g, persona.avatar.shape, persona.avatar.color);
    accessory(g, persona.avatar.accessory, sh.top);
    face(g, emotion, sh.ey, sh.my);
    return svg;
  }

  var ICON_PATHS = {
    think: ["M5 10a6 5 0 1 1 6 5l-3 4 0-4a6 5 0 0 1-3-5z"],
    ask: ["M9 9a3 3 0 1 1 4 3c-1 .7-1 1.2-1 2", "M12 18v.5"],
    create: ["M5 19l1-4 9-9 3 3-9 9z", "M14 7l3 3"],
    share: ["M7 12l10-6M7 12l10 6"],
    wait: ["M7 4h10M7 20h10M8 4c0 5 8 5 8 8s-8 3-8 8M16 4c0 5-8 5-8 8s8 3 8 8"],
    other: []
  };

  function icon(code, size) {
    if (!ACTIONS[code]) code = "other";
    var svg = el("svg", { viewBox: "0 0 24 24", width: size || 28, height: size || 28, "aria-hidden": "true", focusable: "false" });
    var s = { fill: "none", stroke: INK, "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round" };
    ICON_PATHS[code].forEach(function (d) { el("path", Object.assign({ d: d }, s), svg); });
    if (code === "share") [[7, 12], [17, 6], [17, 18]].forEach(function (p) { el("circle", { cx: p[0], cy: p[1], r: 2.5, fill: INK }, svg); });
    if (code === "ask") el("circle", { cx: 12, cy: 18.5, r: 1.2, fill: INK }, svg);
    if (code === "think") [8, 11, 14].forEach(function (x) { el("circle", { cx: x, cy: 10, r: 1, fill: INK }, svg); });
    if (code === "other") [6, 12, 18].forEach(function (x) { el("circle", { cx: x, cy: 12, r: 2, fill: INK }, svg); });
    return svg;
  }

  window.KP_Avatars = { avatar: avatar, icon: icon, EMOTIONS: EMOTIONS, ACTIONS: ACTIONS };
})();
