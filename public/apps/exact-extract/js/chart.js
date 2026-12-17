/* Exact Extract web designer: hand-drawn SVG charts (no libraries). KEV-543.
 * drawProfile: the editable stage chart. drawShot: the simulated-shot traces. */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {};
  var NS = 'http://www.w3.org/2000/svg';
  var W = 640, H = 300, M = { l: 44, r: 44, t: 28, b: 34 };
  var COLORS = { pressure: 'var(--press)', flow: 'var(--flow)', weight: 'var(--weight)', grid: 'var(--line)', axis: 'var(--ink-3)', off: 'var(--tile)', mark: 'var(--ink-3)' };

  function el(name, attrs, parent, text) {
    var n = document.createElementNS(NS, name);
    for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function niceStep(max, ticks) {
    var raw = max / ticks, pow = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), f = raw / pow;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * pow;
  }
  function frame(svg, xMax, yMax, yLabel, y2Max, y2Label) {
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var pw = W - M.l - M.r, ph = H - M.t - M.b;
    var X = function (t) { return M.l + (t / xMax) * pw; };
    var Y = function (v) { return M.t + ph - (v / yMax) * ph; };
    var ys = niceStep(yMax, 5), xs = niceStep(xMax, 6);
    for (var v = 0; v <= yMax + 1e-9; v += ys) {
      el('line', { x1: M.l, x2: W - M.r, y1: Y(v), y2: Y(v), stroke: COLORS.grid }, svg);
      el('text', { x: M.l - 6, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 11, fill: COLORS.axis }, svg, String(+v.toFixed(2)));
    }
    for (var t = 0; t <= xMax + 1e-9; t += xs)
      el('text', { x: X(t), y: H - M.b + 16, 'text-anchor': 'middle', 'font-size': 11, fill: COLORS.axis }, svg, String(t));
    el('text', { x: M.l + pw / 2, y: H - 3, 'text-anchor': 'middle', 'font-size': 11, fill: COLORS.axis }, svg, 'seconds');
    el('text', { x: 4, y: 12, 'font-size': 11, fill: COLORS.axis }, svg, yLabel); // above the top tick, which sits at M.t
    if (y2Max) {
      var y2s = niceStep(y2Max, 5);
      for (var w = 0; w <= y2Max + 1e-9; w += y2s)
        el('text', { x: W - M.r + 6, y: M.t + ph - (w / y2Max) * ph + 4, 'font-size': 11, fill: COLORS.weight }, svg, String(+w.toFixed(1)));
      el('text', { x: W - 4, y: 12, 'text-anchor': 'end', 'font-size': 11, fill: COLORS.weight }, svg, y2Label);
    }
    return { X: X, Y: Y, pw: pw, ph: ph, xMax: xMax, yMax: yMax };
  }

  // opts: {selected: index|null, xMax, yMax (frozen axes while dragging)}
  function drawProfile(svg, recipe, plan, opts) {
    opts = opts || {};
    var end = plan.length ? plan[plan.length - 1].end : 0;
    var xMax = opts.xMax || Math.max(30, Math.ceil(end / 5) * 5);
    var top = 12;
    recipe.stages.forEach(function (s) { top = Math.max(top, s.priority === 1 ? s.flow : s.bar); });
    var yMax = opts.yMax || Math.min(20, Math.max(12, Math.ceil(top)));
    var c = frame(svg, xMax, yMax, 'bar  |  mL/s');
    var geo = { c: c, handles: [] };
    var prev = null;
    plan.forEach(function (seg) {
      if (!seg.pump) {
        el('rect', { x: c.X(seg.start), y: M.t, width: c.X(seg.end) - c.X(seg.start), height: c.ph, fill: COLORS.off }, svg);
        el('text', { x: (c.X(seg.start) + c.X(seg.end)) / 2, y: M.t + 14, 'text-anchor': 'middle', 'font-size': 10, fill: COLORS.axis }, svg, 'pump off');
        prev = { x: c.X(seg.end), v: 0 }; return;
      }
      var v = seg.priority === 1 ? seg.flow : seg.bar;
      var col = seg.priority === 1 ? COLORS.flow : COLORS.pressure;
      var x1 = c.X(seg.start), x2 = c.X(seg.end), y = c.Y(v);
      if (prev) el('line', { x1: x1, x2: x1, y1: c.Y(prev.v), y2: y, stroke: COLORS.mark, 'stroke-width': 1.5, 'stroke-dasharray': '3 3' }, svg);
      el('line', { x1: x1, x2: x2, y1: y, y2: y, stroke: col, 'stroke-width': 3, 'stroke-linecap': 'round' }, svg);
      prev = { x: x2, v: v };
    });
    // Handles last so they sit on top. Stage with 0 s duration still gets a handle at its start.
    var t = 0;
    recipe.stages.forEach(function (s, i) {
      var last = i === recipe.stages.length - 1;
      var v = s.priority === 1 ? s.flow : s.bar, col = s.priority === 1 ? COLORS.flow : COLORS.pressure;
      t += s.time;
      var cx = c.X(t), cy = c.Y(Math.min(v, yMax));
      var gEl = el('g', { 'data-stage': i, tabindex: 0, role: 'slider', class: 'handle' + (opts.selected === i ? ' sel' : ''),
        'aria-label': 'Stage ' + (i + 1) + ' end point, ' + (s.priority === 1 ? 'flow ' + s.flow + ' millilitres per second' : 'pressure ' + s.bar + ' bar') + ', ends at ' + t + ' seconds. Arrow up and down change the target, left and right change the duration.',
        'aria-valuetext': 'stage ' + (i + 1) + ': ' + v + (s.priority === 1 ? ' mL/s' : ' bar') + ' until ' + t + ' s' }, svg);
      el('circle', { cx: cx, cy: cy, r: 14, fill: 'transparent', 'data-stage': i }, gEl);
      el('circle', { cx: cx, cy: cy, r: 7, fill: 'var(--surface)', stroke: col, 'stroke-width': 3, 'data-stage': i }, gEl);
      el('text', { x: cx, y: cy - 12, 'text-anchor': 'middle', 'font-size': 10, fill: col, 'pointer-events': 'none' }, gEl, String(i + 1));
      geo.handles.push({ i: i, last: last });
      if (!last) t += s.awaitTime;
    });
    return geo;
  }

  // samples: simulate().samples; upTo: seconds revealed; full: {xMax, yMax, wMax}
  function drawShot(svg, samples, upTo, full) {
    var c = frame(svg, full.xMax, full.yMax, 'bar  |  mL/s', full.wMax, 'grams');
    var P = [], F = [], Wt = [];
    for (var i = 0; i < samples.length && samples[i].t <= upTo + 1e-9; i++) {
      var s = samples[i], x = c.X(s.t).toFixed(1);
      P.push(x + ',' + c.Y(s.pressure).toFixed(1));
      F.push(x + ',' + c.Y(s.flow).toFixed(1));
      Wt.push(x + ',' + (M.t + c.ph - (s.weight / full.wMax) * c.ph).toFixed(1));
    }
    if (full.target) {
      var ty = M.t + c.ph - (full.target / full.wMax) * c.ph;
      el('line', { x1: M.l, x2: W - M.r, y1: ty, y2: ty, stroke: COLORS.weight, 'stroke-dasharray': '2 4', opacity: 0.6 }, svg);
      el('text', { x: M.l + 4, y: ty - 4, 'font-size': 10, fill: COLORS.weight }, svg, 'target ' + full.target + ' g');
    }
    if (full.stopAt !== null && full.stopAt !== undefined && upTo >= full.stopAt)
      el('line', { x1: c.X(full.stopAt), x2: c.X(full.stopAt), y1: M.t, y2: M.t + c.ph, stroke: COLORS.mark, 'stroke-dasharray': '4 3' }, svg);
    if (P.length > 1) {
      el('polyline', { points: P.join(' '), fill: 'none', stroke: COLORS.pressure, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }, svg);
      el('polyline', { points: F.join(' '), fill: 'none', stroke: COLORS.flow, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }, svg);
      el('polyline', { points: Wt.join(' '), fill: 'none', stroke: COLORS.weight, 'stroke-width': 2, 'stroke-dasharray': '6 3', 'stroke-linejoin': 'round' }, svg);
    }
  }


  // ---- The shot chart in the app's style (drawLive) ----
  // svg is sized to its container so text stays readable on a phone.
  // o: {width, height, xMax, plan, samples, upTo, ghost, marker:{weight,seconds}|null, cursor, setpoints:[{t,v}]}
  var LM = { l: 30, r: 38, t: 10, b: 26 };
  var T_LO = 85, T_HI = 100, Y_MAX = 12;
  function drawLive(svg, o) {
    var Wd = Math.max(240, Math.round(o.width)), Hd = Math.max(160, Math.round(o.height));
    svg.setAttribute('viewBox', '0 0 ' + Wd + ' ' + Hd); svg.setAttribute('width', Wd); svg.setAttribute('height', Hd);
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var pw = Wd - LM.l - LM.r, ph = Hd - LM.t - LM.b, xMax = o.xMax;
    var X = function (t) { return LM.l + (t / xMax) * pw; };
    var Y = function (v) { return LM.t + ph - (Math.min(v, Y_MAX) / Y_MAX) * ph; };
    var YT = function (v) { return LM.t + ph - ((Math.max(T_LO, Math.min(T_HI, v)) - T_LO) / (T_HI - T_LO)) * ph; };
    var ink3 = 'var(--ink-3)', i;
    // stage bands (behind everything)
    (o.plan || []).forEach(function (seg) {
      if (!seg.pump) {
        el('rect', { x: X(seg.start), y: LM.t, width: X(seg.end) - X(seg.start), height: ph, fill: 'var(--ink-3)', 'fill-opacity': 0.14 }, svg);
        return;
      }
      el('rect', { x: X(seg.start), y: LM.t, width: X(seg.end) - X(seg.start), height: ph,
        fill: seg.priority === 1 ? 'var(--s-flow)' : 'var(--s-press)', 'fill-opacity': 0.1 }, svg);
    });
    // grid and axes
    [0, 5, 10].forEach(function (v) {
      el('line', { x1: LM.l, x2: Wd - LM.r, y1: Y(v), y2: Y(v), stroke: 'var(--line)' }, svg);
      el('text', { x: LM.l - 6, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 10, fill: ink3 }, svg, String(v));
    });
    [100, 95, 90, 85].forEach(function (v) {
      el('text', { x: Wd - LM.r + 5, y: YT(v) + 4, 'font-size': 10, fill: 'var(--s-temp)' }, svg, v + '°');
    });
    var xs = xMax > 90 ? 30 : 20;
    for (var t = 0; t <= xMax + 1e-9; t += xs) {
      el('line', { x1: X(t), x2: X(t), y1: LM.t, y2: LM.t + ph, stroke: 'var(--line)', 'stroke-dasharray': '2 4' }, svg);
      el('text', { x: X(t) + (t === 0 ? 2 : 0), y: Hd - LM.b + 14, 'text-anchor': t === 0 ? 'start' : 'middle', 'font-size': 10, fill: ink3 }, svg, String(t));
    }
    el('text', { x: Wd - LM.r, y: Hd - 3, 'text-anchor': 'end', 'font-size': 10, fill: ink3 }, svg, 'seconds');
    // planned curve, dashed
    var prev = null;
    (o.plan || []).forEach(function (seg) {
      if (!seg.pump) { prev = { x: X(seg.end), y: Y(0) }; return; }
      var v = seg.priority === 1 ? seg.flow : seg.bar, y = Y(v), col = seg.priority === 1 ? 'var(--s-flow)' : 'var(--s-press)';
      if (prev) el('line', { x1: X(seg.start), x2: X(seg.start), y1: prev.y, y2: y, stroke: col, 'stroke-opacity': 0.7, 'stroke-width': 1.5, 'stroke-dasharray': '4 3' }, svg);
      el('line', { x1: X(seg.start), x2: X(seg.end), y1: y, y2: y, stroke: col, 'stroke-opacity': 0.7, 'stroke-width': 1.5, 'stroke-dasharray': '4 3' }, svg);
      prev = { x: X(seg.end), y: y };
    });
    if (o.setpoints && o.setpoints.length > 1) {
      var sp = o.setpoints.map(function (p) { return X(p.t).toFixed(1) + ',' + Y(p.v).toFixed(1); });
      el('polyline', { points: sp.join(' '), fill: 'none', stroke: 'var(--s-press)', 'stroke-opacity': 0.7, 'stroke-width': 1.5, 'stroke-dasharray': '4 3' }, svg);
    }
    // lines
    function line(samples, upTo, ghost) {
      if (!samples || samples.length < 2) return;
      var series = [['pressure', Y, 'var(--s-press)'], ['pumpFlow', Y, 'var(--s-flow)'], ['flow', Y, 'var(--s-cup)']];
      if (!ghost) series.push(['temp', YT, 'var(--s-temp)']);
      series.forEach(function (sr) {
        var pts = [];
        for (var j = 0; j < samples.length && samples[j].t <= upTo + 1e-9; j++) {
          var v = samples[j][sr[0]];
          if (typeof v === 'number') pts.push(X(samples[j].t).toFixed(1) + ',' + sr[1](v).toFixed(1));
        }
        if (pts.length > 1) el('polyline', { points: pts.join(' '), fill: 'none', stroke: sr[2], 'stroke-width': ghost ? 1.5 : 2.2,
          'stroke-opacity': ghost ? 0.3 : 1, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, svg);
      });
    }
    if (o.ghost) line(o.ghost, 1e9, true);
    line(o.samples, o.upTo === undefined ? 1e9 : o.upTo, false);
    if (o.marker && o.marker.seconds <= xMax) {
      var mx = X(o.marker.seconds), left = mx > Wd - LM.r - 90;
      el('line', { x1: mx, x2: mx, y1: LM.t, y2: LM.t + ph, stroke: 'var(--ink-2)', 'stroke-dasharray': '1 3', 'stroke-width': 1.5 }, svg);
      el('text', { x: mx + (left ? -5 : 5), y: LM.t + 12, 'text-anchor': left ? 'end' : 'start', 'font-size': 11, 'font-weight': 600, fill: 'var(--ink)' }, svg, 'Stops at ' + o.marker.weight + ' g');
      el('text', { x: mx + (left ? -5 : 5), y: LM.t + 25, 'text-anchor': left ? 'end' : 'start', 'font-size': 10, fill: ink3 }, svg, Math.round(o.marker.seconds) + ' s last time');
    }
    if (o.cursor && o.upTo !== undefined && o.upTo <= xMax)
      el('line', { x1: X(o.upTo), x2: X(o.upTo), y1: LM.t, y2: LM.t + ph, stroke: 'var(--ink)', 'stroke-width': 1.5 }, svg);
    return { X: X, pw: pw, left: LM.l, right: LM.r };
  }

  // Screen point -> data coordinates for dragging.
  function toData(svg, geo, clientX, clientY) {
    var pt = svg.createSVGPoint(); pt.x = clientX; pt.y = clientY;
    var p = pt.matrixTransform(svg.getScreenCTM().inverse()), c = geo.c;
    return { t: (p.x - M.l) / c.pw * c.xMax, v: (M.t + c.ph - p.y) / c.ph * c.yMax };
  }

  EE.chart = { drawProfile: drawProfile, drawShot: drawShot, drawLive: drawLive, LM: LM, toData: toData, COLORS: COLORS };
  if (typeof module === 'object' && module.exports) module.exports = EE.chart;
})(typeof globalThis !== 'undefined' ? globalThis : this);
