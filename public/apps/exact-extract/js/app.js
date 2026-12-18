/* Exact Extract demo: page wiring. KEV-543.
 * The main screen walks the dial-in loop: pick a profile, pull a shot, adjust
 * the grinder, pull again. Other screens (profiles, editor, history, shot
 * detail, free run) replace the app frame the way the iPad app's sheets do.
 * Everything runs in the browser; the shot comes from js/sim.js. */
(function () {
  'use strict';
  var EE = window.EE, C = EE.curve, S = EE.sim, ST = EE.store, CH = EE.chart;
  var $ = function (id) { return document.getElementById(id); };
  var SCREENS = ['Main', 'Profiles', 'Editor', 'History', 'Detail', 'Free'];
  var HOLD_MS = 600, HISTORY_MAX = 60, GRIND_MIN = 130, GRIND_MAX = 230;

  // ---------- helpers ----------
  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'class') e.className = attrs[k];
      else if (attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function svgEl() { var s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('class', 'chart'); s.setAttribute('role', 'img'); s.setAttribute('focusable', 'false'); return s; }
  function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
  function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function f0(x) { return f1(x).replace('.0', ''); }
  function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); return e; }
  function announce(msg) { $('live').textContent = ''; setTimeout(function () { $('live').textContent = msg; }, 30); }
  function uid() { return 's' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }

  // ---------- state ----------
  var profiles = ST.loadProfiles(), history = ST.loadHistory();
  var selId = profiles[0].id;
  // The recipe as it will run: starts from the profile, and the recipe tiles
  // override it without saving, as the app's do (RecipeCard). KEV-543.
  var grindUm = profiles[0].grindUm, doseG = profiles[0].dose, yieldG = profiles[0].weight, adjKind = 'grind';
  function loadWork(p) { grindUm = p.grindUm; doseG = p.dose; yieldG = p.weight; }
  function workKey() { return grindUm + '/' + doseG + '/' + yieldG; }
  var speed = 2, ghostOn = true, screen = 'Main', adjOpen = false, backTo = 'Main';
  var run = { phase: 'idle' };           // idle | running | done
  var steps = { pull: false, adjust: false, again: false }, pulls = 0, lastPullKey = null;
  var adjEls = null, liveEls = null, detailDraw = null, freeDraw = null, fr = null, timer = null;

  function cur() { return profiles.filter(function (p) { return p.id === selId; })[0] || profiles[0]; }
  function recipe() { var rc = ST.recipeOf(cur()); rc.weight = yieldG; return rc; }
  function lastShotFor(id) { return history.filter(function (s) { return s.profileId === id && s.endedBy !== 'stopped'; })[0] || null; }
  function persistProfiles() { ST.saveProfiles(profiles); }
  function running() { return run.phase === 'running'; }

  // ---------- screens ----------
  function show(name) {
    screen = name;
    SCREENS.forEach(function (n) { $('v' + n).hidden = n !== name; });
    if (name === 'Main') renderAll();
    else if (name === 'Profiles') renderProfiles();
    else if (name === 'History') renderHistory();
  }

  // ---------- main: sidebar ----------
  function renderSidebar() {
    var box = clear($('profileList'));
    profiles.forEach(function (p) {
      var b = h('button', { type: 'button', class: 'prow', role: 'radio', 'aria-checked': p.id === selId ? 'true' : 'false',
        'aria-label': p.name + ', ' + (p.bean ? p.bean + ', ' : '') + p.grindUm + ' micrometres' }, [
        h('b', { text: p.name }), h('small', { text: (p.bean ? p.bean + ' · ' : '') + p.grindUm + ' µm' })]);
      b.disabled = running();
      b.addEventListener('click', function () { selectProfile(p.id); });
      box.appendChild(b);
    });
    ['manageBtn', 'historyBtn', 'freeBtn'].forEach(function (id) { $(id).disabled = running(); });
  }
  function selectProfile(id) {
    if (running() || id === selId) return;
    selId = id; loadWork(cur()); run = { phase: 'idle' }; adjOpen = false;
    renderAll(); announce('Selected ' + cur().name + '.');
  }

  // ---------- main: title row ----------
  function ghostShot() { return run.phase === 'idle' ? lastShotFor(selId) : run.ghostShot; }
  function ghostToggle() {
    var b = h('button', { type: 'button', class: 'btn', text: 'Previous shot', 'aria-pressed': ghostOn ? 'true' : 'false',
      'aria-label': 'Show the previous shot faintly on the chart' });
    b.addEventListener('click', function () { ghostOn = !ghostOn; b.setAttribute('aria-pressed', ghostOn ? 'true' : 'false'); renderChart(); });
    return b;
  }
  function renderTitle() {
    var p = cur(), box = clear($('titleRow'));
    box.appendChild(h('h2', { text: p.name }));
    box.appendChild(h('span', { class: 'bean', text: (p.bean ? p.bean + ' · ' : '') + f1(doseG) + ' g in, ' + yieldG + ' g out' }));
    if (ghostShot()) box.appendChild(ghostToggle());
    if (run.phase === 'idle') {
      var clone = h('button', { type: 'button', class: 'btn', text: 'Clone', 'aria-label': 'Clone this profile' });
      var edit = h('button', { type: 'button', class: 'btn', text: 'Edit', 'aria-label': 'Edit this profile' });
      clone.addEventListener('click', function () { cloneProfile(p.id); });
      edit.addEventListener('click', function () { openEditor(p.id, 'Main'); });
      box.appendChild(clone); box.appendChild(edit);
    } else {
      var ro = h('span', { class: 'readouts', role: 'group', 'aria-label': 'Shot readout' });
      liveEls = { time: h('span', { class: 'big', text: '0.0' }), weight: h('span', { class: 'big', text: '0.0' }), ratio: h('span', { class: 'ratio', text: '1:0.0' }) };
      ro.appendChild(h('span', {}, [liveEls.time, h('small', { text: ' s' })]));
      ro.appendChild(h('span', {}, [liveEls.weight, h('small', { text: ' / ' + (run.target || yieldG) + ' g' })]));
      ro.appendChild(liveEls.ratio);
      box.appendChild(ro);
      updateReadouts();
    }
  }

  // ---------- main: chart, ribbon, legend ----------
  function xMaxFor(plan) {
    var end = plan.length ? plan[plan.length - 1].end : 0, g = ghostShot();
    return Math.ceil(Math.max(30, end, g && ghostOn ? g.seconds + 5 : 0) / 5) * 5;
  }
  function renderChart() {
    if (screen !== 'Main') return;
    var box = $('chartBox'), plan = S.plan(recipe()), g = ghostOn ? ghostShot() : null;
    var upTo = run.phase === 'running' ? run.t : run.phase === 'done' ? 1e9 : -1;
    CH.drawLive($('liveChart'), { width: box.clientWidth, height: box.clientHeight, xMax: xMaxFor(plan), plan: plan,
      samples: run.phase === 'idle' ? null : run.res.samples, upTo: upTo, ghost: g ? g.samples : null, cursor: run.phase === 'running',
      marker: g ? { weight: cur().weight, seconds: g.seconds } : null });
    renderRibbon(plan);
    $('liveChart').setAttribute('aria-label', 'Shot chart: pressure, pump flow, flow into the cup and brew temperature over time, with the planned curve dashed.' +
      (run.phase === 'done' ? ' Final time ' + f1(run.seconds) + ' seconds.' : '') +
      (g ? ' The previous shot stopped at ' + cur().weight + ' grams after ' + Math.round(g.seconds) + ' seconds.' : ''));
  }
  function renderRibbon(plan) {
    var box = clear($('ribbon')), xMax = xMaxFor(plan), t = run.phase === 'running' ? run.t : -1;
    plan.forEach(function (seg) {
      var dur = seg.end - seg.start, flow = seg.priority === 1;
      var title = !seg.pump ? 'Wait' : flow ? f0(seg.flow) + ' mL/s' : f0(seg.bar) + ' bar';
      var now = t >= seg.start && t < seg.end, past = t >= seg.end;
      var detail = now ? Math.max(0, Math.ceil(seg.end - t)) + ' s left' : past ? 'done' : dur + ' s';
      var b = h('div', { class: 'blk' + (seg.pump ? '' : ' wait'), 'aria-label': title + ', ' + detail }, [h('b', { text: title }), h('span', { text: detail })]);
      b.style.left = (seg.start / xMax * 100) + '%'; b.style.width = 'calc(' + (dur / xMax * 100) + '% - 2px)';
      b.style.setProperty('--c', flow ? 'var(--s-flow)' : 'var(--s-press)');
      if (seg.pump && (now || past)) {
        var fill = h('i', { class: 'bf' }); fill.style.width = (now ? (t - seg.start) / dur * 100 : 100) + '%';
        b.insertBefore(fill, b.firstChild);
      }
      box.appendChild(b);
    });
  }
  function legendInto(box, withTargets) {
    var items = [['dash', 'var(--s-press)', 'Target pressure'], ['dash', 'var(--s-flow)', 'Target flow'], ['', 'var(--s-press)', 'Pressure (bar)'],
      ['', 'var(--s-flow)', 'Pump flow (mL/s)'], ['', 'var(--s-cup)', 'In the cup (g/s)'], ['', 'var(--s-temp)', 'Brew temp (°C, right)']];
    if (!withTargets) items = items.slice(2);
    items.forEach(function (it) {
      var i = h('i', { class: it[0] }); i.style.setProperty('--c', it[1]);
      box.appendChild(h('span', {}, [i, it[2]]));
    });
  }

  // ---------- main: recipe card ----------
  function renderRecipe() {
    var card = clear($('recipe')), p = cur();
    adjEls = null;
    if (run.phase === 'running') {
      var tiles = h('div', { class: 'tiles live', role: 'group', 'aria-label': 'Live readings' });
      [['Pressure', 'bar', 'p'], ['Pump flow', 'mL/s', 'f'], ['In the cup', 'g/s', 'c'], ['Brew temp', '°C', 't']].forEach(function (x) {
        var val = h('span', { text: '0.0' }), sub = x[2] === 'p' ? h('span', { class: 's', text: '' }) : null;
        liveEls[x[2]] = val; if (sub) liveEls.target = sub;
        tiles.appendChild(h('div', { class: 'tile' }, [h('span', { class: 'k', text: x[0] }), h('span', { class: 'v' }, [val, h('small', { text: ' ' + x[1] })]), sub]));
      });
      card.appendChild(tiles);
      return;
    }
    if (run.phase === 'done') card.appendChild(resultBlock());
    card.appendChild(tilesRow());
    if (adjOpen) card.appendChild(adjuster());
    if (run.phase === 'idle') {
      var last = lastShotFor(p.id);
      card.appendChild(h('p', { class: 'lastline' }, [last ? 'Last shot: ' + f1(last.seconds) + ' s · ' + f1(last.weight) + ' g' : 'No shots on this profile yet']));
      if (!adjOpen && !last) card.appendChild(h('p', { class: 'hint', text: 'Tap Grind, Dose, or Yield to change it, or hold Start to pull a first shot.' }));
    }
  }
  // The three recipe knobs and their rulers, ranged as the app's (RecipeCard). KEV-543.
  var KNOBS = {
    grind: { label: 'Grind', unit: 'µm', min: GRIND_MIN, max: GRIND_MAX, step: 1, tick: 2, major: 10, sub: 'burr gap', title: 'Adjust grinder',
      aria: 'Grind setting, burr gap in micrometres. Finer is smaller.', spoken: 'micrometres',
      get: function () { return grindUm; }, set: function (v) { grindUm = v; }, prof: function (p) { return p.grindUm; }, save: function (p, v) { p.grindUm = v; } },
    dose: { label: 'Dose', unit: 'g', min: 14, max: 24, step: 0.1, tick: 0.1, major: 1, sub: 'in the basket', title: 'Adjust dose',
      aria: 'Dose, grams of ground coffee in the basket.', spoken: 'grams',
      get: function () { return doseG; }, set: function (v) { doseG = v; }, prof: function (p) { return p.dose; }, save: function (p, v) { p.dose = v; } },
    yield: { label: 'Yield', unit: 'g', min: 10, max: 80, step: 1, tick: 1, major: 10, title: 'Adjust yield',
      aria: 'Yield, grams in the cup. The shot stops here.', spoken: 'grams',
      get: function () { return yieldG; }, set: function (v) { yieldG = v; }, prof: function (p) { return p.weight; }, save: function (p, v) { p.weight = v; } }
  };
  function knobText(k, v) { return k.step < 1 ? f1(v) : String(v); }
  function tilesRow() {
    var p = cur(), tiles = h('div', { class: 'tiles', role: 'group', 'aria-label': 'Recipe' });
    ['grind', 'dose', 'yield'].forEach(function (key) {
      var k = KNOBS[key], v = k.get(), pv = k.prof(p), open = adjOpen && adjKind === key, over = v !== pv;
      var sub = over ? 'profile: ' + knobText(k, pv) + ' ' + k.unit : key === 'yield' ? '1:' + f1(yieldG / doseG) + ' · stops here' : k.sub;
      var t = h('button', { type: 'button', class: 'tile', 'aria-expanded': open ? 'true' : 'false', id: key + 'Tile',
        'aria-label': k.label + ' ' + knobText(k, v) + ' ' + k.spoken + (over ? ', not saved to the profile' : '') + '. Open the ' + k.label.toLowerCase() + ' adjustment.' }, [
        h('span', { class: 'k', text: k.label }), h('span', { class: 'v' }, [h('span', { id: key + 'TileV', text: knobText(k, v) }), h('small', { text: ' ' + k.unit })]),
        h('span', { class: 's' + (over ? ' ov' : ''), id: key + 'TileS', text: sub })]);
      t.addEventListener('click', function () { adjOpen = !(adjOpen && adjKind === key); adjKind = key; renderRecipe(); if (adjOpen && adjEls) adjEls.ruler.focus(); });
      tiles.appendChild(t);
    });
    return tiles;
  }
  function resultBlock() {
    var s = run.shot;
    var rate = h('button', { type: 'button', class: 'btn', text: 'Rate this shot', 'aria-label': 'Rate this shot' });
    rate.addEventListener('click', function () { openDetail(s.id, 'Main'); });
    var kids = [h('span', {}, [h('b', { text: f1(s.weight) + ' g' }), ' in ', h('b', { text: f1(s.seconds) + ' s' })])];
    if (s.endedBy === 'stopped') kids.push(h('span', { class: 'note' }, ['Stopped early']));
    kids.push(rate);
    return h('div', { class: 'result', role: 'group', 'aria-label': 'Shot result' }, kids);
  }

  // ---- recipe adjustment: one ruler for whichever tile is open ----
  function adjuster() {
    var k = KNOBS[adjKind], p = cur(), wrap = h('div', { class: 'adj' });
    var big = h('span', { class: 'big' }), prof = h('span', { class: 'prof' });
    wrap.appendChild(h('h3', { text: k.title }));
    wrap.appendChild(h('div', { class: 'top' }, [big, prof]));
    var ruler = h('div', { class: 'ruler', role: 'slider', tabindex: '0', 'aria-label': k.aria, 'aria-valuemin': k.min, 'aria-valuemax': k.max });
    var pct = function (v) { return ((v - k.min) / (k.max - k.min) * 100) + '%'; };
    var nT = Math.round((k.max - k.min) / k.tick), perMajor = Math.round(k.major / k.tick);
    for (var i = 0; i <= nT; i++) {
      var v = k.min + i * k.tick, major = i % perMajor === 0, tk = h('i', { class: 'tk' + (major ? ' mj' : '') });
      tk.style.left = pct(v); tk.style.height = major ? '22px' : '11px';
      ruler.appendChild(tk);
      if (major) { var lb = h('span', { class: 'lb', text: String(Math.round(v)) }); lb.style.left = pct(v); ruler.appendChild(lb); }
    }
    var pm = h('i', { class: 'pm', 'aria-hidden': 'true' }); pm.style.left = pct(k.prof(p)); ruler.appendChild(pm);
    var th = h('i', { class: 'th', 'aria-hidden': 'true' }); ruler.appendChild(th);
    wrap.appendChild(ruler);
    var status = h('span', { class: 'grow' }), what = k.label.toLowerCase();
    var revert = h('button', { type: 'button', class: 'btn', text: 'Revert', 'aria-label': 'Revert to the profile ' + what });
    var save = h('button', { type: 'button', class: 'btn', text: 'Save to profile', 'aria-label': 'Save this ' + what + ' to the profile' });
    var done = h('button', { type: 'button', class: 'btn', text: 'Done', 'aria-label': 'Close the ' + what + ' adjustment' });
    wrap.appendChild(h('div', { class: 'acts' }, [status, revert, save, done]));
    adjEls = { big: big, prof: prof, ruler: ruler, th: th, status: status, revert: revert, save: save, pct: pct };
    function valueAt(clientX) {
      var r = ruler.getBoundingClientRect();
      return k.min + clamp((clientX - r.left) / r.width, 0, 1) * (k.max - k.min);
    }
    ruler.addEventListener('pointerdown', function (e) { ruler.setPointerCapture(e.pointerId); ruler.focus(); setKnob(valueAt(e.clientX)); e.preventDefault(); });
    ruler.addEventListener('pointermove', function (e) { if (ruler.hasPointerCapture && ruler.hasPointerCapture(e.pointerId)) setKnob(valueAt(e.clientX)); });
    ruler.addEventListener('keydown', function (e) {
      if (e.key === 'Home') { setKnob(k.min); e.preventDefault(); return; }
      if (e.key === 'End') { setKnob(k.max); e.preventDefault(); return; }
      var d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 }[e.key];
      if (!d) return;
      e.preventDefault(); setKnob(k.get() + d * (e.shiftKey && Math.abs(d) === 1 ? 5 : 1) * k.step);
    });
    revert.addEventListener('click', function () { setKnob(k.prof(cur())); });
    save.addEventListener('click', function () { k.save(cur(), k.get()); persistProfiles(); renderSidebar(); adjUpdate(); announce('Saved ' + knobText(k, k.get()) + ' ' + k.spoken + ' to the profile.'); });
    done.addEventListener('click', function () { adjOpen = false; renderRecipe(); var tl = $(adjKind + 'Tile'); if (tl) tl.focus(); });
    adjUpdate();
    return wrap;
  }
  function adjUpdate() {
    if (!adjEls) return;
    var k = KNOBS[adjKind], p = cur(), v = k.get(), pv = k.prof(p), same = v === pv;
    adjEls.big.textContent = knobText(k, v) + ' ' + k.unit;
    adjEls.prof.textContent = 'profile: ' + knobText(k, pv) + ' ' + k.unit;
    adjEls.th.style.left = adjEls.pct(v);
    adjEls.ruler.setAttribute('aria-valuenow', v); adjEls.ruler.setAttribute('aria-valuetext', knobText(k, v) + ' ' + k.spoken);
    adjEls.status.textContent = same ? 'The profile’s ' + k.label.toLowerCase() : 'Not saved to the profile';
    adjEls.revert.disabled = same; adjEls.save.disabled = same;
  }
  function setKnob(v) {
    var k = KNOBS[adjKind];
    v = clamp(Math.round(v / k.step) * k.step, k.min, k.max);
    v = Math.round(v * 10) / 10; // 0.1 g steps without float dust
    if (v === k.get()) return;
    k.set(v);
    // The open tile, the title's "18 g in, 36 g out" and the ratio follow
    // the ruler; a full redraw would steal the ruler's focus.
    var tv = $(adjKind + 'TileV'); if (tv) tv.textContent = knobText(k, v);
    var ts = $(adjKind + 'TileS'), pv = k.prof(cur());
    if (ts) { ts.textContent = v !== pv ? 'profile: ' + knobText(k, pv) + ' ' + k.unit : adjKind === 'yield' ? '1:' + f1(yieldG / doseG) + ' · stops here' : k.sub; ts.classList.toggle('ov', v !== pv); }
    var ys = $('yieldTileS'); if (ys && adjKind === 'dose' && yieldG === cur().weight) ys.textContent = '1:' + f1(yieldG / doseG) + ' · stops here';
    adjUpdate(); if (run.phase === 'idle') renderTitle(); else if (run.phase === 'done') { renderTitle(); updateReadouts(); }
    if (steps.pull && lastPullKey !== null && workKey() !== lastPullKey && !steps.adjust) { steps.adjust = true; renderSteps(); }
  }

  // ---------- main: start card, status ----------
  function renderStart() {
    var r = running(), done = run.phase === 'done', rec = recipe();
    var bad = C.validate(rec).length > 0 || !rec.stages.length;
    $('startBtn').hidden = r; $('holdHint').hidden = r;
    $('startLbl').textContent = done ? 'Start next' : 'Start';
    $('startBtn').setAttribute('aria-label', (done ? 'Start the next shot' : 'Start the shot') + '. Press and hold for about half a second.');
    $('startBtn').disabled = bad;
    $('stopBtn').disabled = !r; $('resetBtn').disabled = run.phase !== 'done'; $('resumeBtn').disabled = true;
    $('holdHint').textContent = bad ? 'This profile needs fixing before it can run. Choose Edit.' : 'Press and hold to start. Space or Enter works too.';
  }
  function renderSteps() {
    Array.prototype.forEach.call($('steps').children, function (li) {
      var on = steps[li.getAttribute('data-step')];
      li.classList.toggle('done', !!on);
      li.setAttribute('aria-label', li.textContent + (on ? ', done' : ', not done yet'));
    });
  }
  function renderSpeed() {
    Array.prototype.forEach.call(document.querySelectorAll('.speed button'), function (b) {
      b.setAttribute('aria-checked', Number(b.getAttribute('data-speed')) === speed ? 'true' : 'false');
    });
  }
  function renderAll() {
    renderSidebar(); renderTitle(); renderRecipe(); renderStart(); renderChart(); renderSteps();
    $('brewT').textContent = '93.2';
  }

  // ---------- running a shot ----------
  function startShot() {
    if (running() || screen !== 'Main') return;
    var p = cur(), r = recipe();
    if (C.validate(r).length || !r.stages.length) return;
    var res = S.simulate(r, { dose: doseG, target: yieldG, grindUm: grindUm });
    run = { phase: 'running', res: res, t: 0, t0: performance.now(), ghostShot: lastShotFor(p.id), profileId: p.id, grindUm: grindUm, dose: doseG, target: yieldG, key: workKey(),
      seconds: res.stoppedAt === null ? res.samples[res.samples.length - 1].t : res.stoppedAt };
    adjOpen = false; renderAll(); announce('Shot started.');
    clearInterval(timer); timer = setInterval(tick, 50);
  }
  function sampleAt(t) { return run.res.samples[Math.min(run.res.samples.length - 1, Math.floor(t / S.PARAMS.sampleEvery + 1e-9))]; }
  function updateReadouts() {
    if (!liveEls || !liveEls.time || !run.res) return;
    var s = running() ? sampleAt(run.t) : run.res.samples[run.res.samples.length - 1];
    var stopAt = run.res.stoppedAt, shown = stopAt !== null && stopAt !== undefined ? Math.min(s.t, stopAt) : s.t;
    liveEls.time.textContent = f1(shown); liveEls.weight.textContent = f1(s.weight);
    liveEls.ratio.textContent = '1:' + f1(s.weight / run.dose);
  }
  function tick() {
    var last = run.res.samples[run.res.samples.length - 1];
    run.t = (performance.now() - run.t0) / 1000 * speed;
    if (run.t >= last.t) { finishShot(false); return; }
    var s = sampleAt(run.t);
    updateReadouts();
    if (liveEls && liveEls.p) {
      liveEls.p.textContent = f1(s.pressure); liveEls.f.textContent = f1(s.pumpFlow); liveEls.c.textContent = f1(s.flow); liveEls.t.textContent = f1(s.temp);
      var seg = S.plan(recipe()).filter(function (x) { return run.t >= x.start && run.t < x.end; })[0];
      liveEls.target.textContent = seg && seg.pump ? 'target ' + (seg.priority === 1 ? f1(seg.flow) + ' mL/s' : f0(seg.bar) + ' bar') : 'pump off';
    }
    $('brewT').textContent = f1(s.temp);
    renderChart();
  }
  function finishShot(byUser) {
    clearInterval(timer); timer = null;
    var res = run.res, samples = res.samples, seconds = run.seconds, endedBy = res.endedBy;
    if (byUser) {
      var t = Math.min(run.t, samples[samples.length - 1].t);
      samples = samples.filter(function (s) { return s.t <= t + 1e-9; });
      if (samples.length < 2) samples = res.samples.slice(0, 2);
      seconds = Math.min(t, run.seconds); endedBy = 'stopped';
    }
    var shot = { id: uid(), at: Date.now(), profileId: run.profileId, profileName: cur().name, grindUm: run.grindUm, dose: run.dose,
      target: run.target, seconds: Math.round(seconds * 10) / 10, weight: samples[samples.length - 1].weight, endedBy: endedBy,
      samples: ST.downsample(samples, 5), rating: { acidity: null, bitterness: null, sweetness: null, body: null, overall: null } };
    if (!byUser || shot.seconds >= 5) { history.unshift(shot); history = history.slice(0, HISTORY_MAX); ST.saveHistory(history); }
    run.phase = 'done'; run.shot = shot; run.seconds = shot.seconds;
    run.res = { samples: samples, stoppedAt: byUser ? null : res.stoppedAt, endedBy: endedBy };
    if (!byUser) {
      if (pulls > 0 && run.key !== lastPullKey) { steps.adjust = true; steps.again = true; }
      steps.pull = true; pulls++; lastPullKey = run.key;
    }
    adjOpen = true; adjKind = 'grind'; renderAll(); updateReadouts();
    announce('Shot finished: ' + f1(shot.weight) + ' grams in ' + f1(shot.seconds) + ' seconds. ' + (byUser ? 'Stopped early.' : ''));
  }
  function resetRun() {
    if (running()) return;
    run = { phase: 'idle' }; adjOpen = false; renderAll();
  }

  // ---------- hold to start (main screen and free run) ----------
  function bindHold(btn, onFire) {
    var raf = 0, t0 = 0, active = false, viaKey = false;
    function frame() {
      var p = clamp((performance.now() - t0) / HOLD_MS, 0, 1);
      btn.style.setProperty('--p', p);
      if (p >= 1) { end(true); onFire(); return; }
      raf = requestAnimationFrame(frame);
    }
    function begin() { if (active || btn.disabled) return; active = true; t0 = performance.now(); raf = requestAnimationFrame(frame); }
    function end(keep) { cancelAnimationFrame(raf); active = false; if (keep) setTimeout(function () { btn.style.setProperty('--p', 0); }, 200); else btn.style.setProperty('--p', 0); }
    btn.addEventListener('pointerdown', function (e) { if (e.button > 0) return; try { btn.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } begin(); e.preventDefault(); });
    btn.addEventListener('pointerup', function () { end(false); });
    btn.addEventListener('pointercancel', function () { end(false); });
    btn.addEventListener('contextmenu', function (e) { e.preventDefault(); });
    btn.addEventListener('keydown', function (e) {
      if (e.key !== ' ' && e.key !== 'Enter') return;
      e.preventDefault(); if (!e.repeat) { viaKey = true; begin(); }
    });
    btn.addEventListener('keyup', function (e) { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); end(false); viaKey = false; } });
    btn.addEventListener('blur', function () { end(false); });
    // Assistive tech activates with a plain click and cannot hold, so let that start it.
    btn.addEventListener('click', function (e) { if (e.detail === 0 && !viaKey && !btn.disabled) onFire(); });
  }

  // ---------- profiles ----------
  function describe(p) {
    var top = p.stages.reduce(function (m, s) { return Math.max(m, s.priority === 1 ? 0 : s.bar); }, 0), n = p.stages.length;
    return f0(p.dose) + ' g → ' + p.weight + ' g · 1:' + f1(p.weight / p.dose) + ' · ' + n + ' stage' + (n === 1 ? '' : 's') + (top > 0 ? ' · up to ' + f1(top) + ' bar' : '');
  }
  function cloneProfile(id) {
    var src = profiles.filter(function (p) { return p.id === id; })[0]; if (!src) return;
    var copy = JSON.parse(JSON.stringify(src)); copy.id = uid(); copy.name = (src.name + ' copy').slice(0, 60);
    profiles.splice(profiles.indexOf(src) + 1, 0, copy); persistProfiles();
    if (screen === 'Main') { selId = copy.id; loadWork(copy); run = { phase: 'idle' }; renderAll(); }
    announce('Cloned as ' + copy.name + '.');
  }
  function renderProfiles() {
    var root = clear($('vProfiles'));
    var done = h('button', { type: 'button', class: 'btn', text: 'Done' }), add = h('button', { type: 'button', class: 'btn', text: 'New profile', 'aria-label': 'Add a new profile' });
    done.addEventListener('click', function () { show('Main'); });
    add.addEventListener('click', function () {
      var p = { id: uid(), name: 'New profile', bean: '', dose: 18, grindUm: 180, weight: 36,
        stages: [{ time: 5, bar: 3, flow: 2, awaitTime: 0, priority: 0 }, { time: 40, bar: 9, flow: 2, awaitTime: 0, priority: 0 }] };
      profiles.push(p); persistProfiles(); openEditor(p.id, 'Profiles');
    });
    root.appendChild(h('div', { class: 'bar' }, [done, h('h2', { text: 'Profiles' }), add]));
    var list = h('div', { class: 'list', role: 'list' });
    profiles.forEach(function (p) {
      var radio = h('button', { type: 'button', class: 'radio', role: 'radio', 'aria-checked': p.id === selId ? 'true' : 'false', 'aria-label': 'Use ' + p.name });
      radio.addEventListener('click', function () { selId = p.id; loadWork(p); run = { phase: 'idle' }; renderProfiles(); });
      var main = h('div', { class: 'main' }, [h('b', { text: p.name }), h('small', { text: describe(p) }), h('small', { text: (p.bean ? p.bean + ' · ' : '') + p.grindUm + ' µm' })]);
      var edit = h('button', { type: 'button', class: 'btn', text: 'Edit', 'aria-label': 'Edit ' + p.name });
      var clone = h('button', { type: 'button', class: 'btn', text: 'Clone', 'aria-label': 'Clone ' + p.name });
      var del = h('button', { type: 'button', class: 'btn danger', text: 'Delete', 'aria-label': 'Delete ' + p.name });
      del.disabled = profiles.length <= 1;
      edit.addEventListener('click', function () { openEditor(p.id, 'Profiles'); });
      clone.addEventListener('click', function () { cloneProfile(p.id); renderProfiles(); });
      var armed = 0;
      del.addEventListener('click', function () {
        if (!armed) { armed = setTimeout(function () { armed = 0; del.textContent = 'Delete'; }, 4000); del.textContent = 'Tap again to delete'; return; }
        clearTimeout(armed);
        profiles.splice(profiles.indexOf(p), 1);
        if (selId === p.id) { selId = profiles[0].id; loadWork(profiles[0]); run = { phase: 'idle' }; }
        persistProfiles(); renderProfiles(); announce('Deleted ' + p.name + '.');
      });
      list.appendChild(h('div', { class: 'item', role: 'listitem' }, [radio, main, h('div', { class: 'acts' }, [edit, clone, del])]));
    });
    root.appendChild(list);
    root.appendChild(h('p', { class: 'hint', text: 'These profiles are examples written for this demo. Your changes are saved in this browser only.' }));
  }
  function openEditor(id, from) {
    var p = profiles.filter(function (x) { return x.id === id; })[0]; if (!p) return;
    backTo = from; show('Editor');
    EE.editor.mount($('vEditor'), p, {
      onChange: function () { persistProfiles(); },
      onDone: function () {
        p.name = String(p.name || '').trim() || 'Untitled profile';
        p.grindUm = clamp(Math.round(isFinite(p.grindUm) ? p.grindUm : 180), GRIND_MIN, GRIND_MAX);
        p.dose = isFinite(p.dose) ? clamp(p.dose, 5, 30) : 18; p.weight = isFinite(p.weight) ? clamp(Math.round(p.weight), 1, 200) : 36;
        persistProfiles();
        if (p.id === selId) { loadWork(p); run = { phase: 'idle' }; }
        show(backTo);
      }
    });
  }

  // ---------- history and shot detail ----------
  var AXES = [['acidity', 'Acidity', 'Flat', 'Sour'], ['bitterness', 'Bitterness', 'Hollow', 'Harsh'],
    ['sweetness', 'Sweetness', 'Lacking', 'Cloying'], ['body', 'Body', 'Watery', 'Muddy']];
  function dayLabel(ms) {
    var d = new Date(ms), n = new Date(), y = new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1);
    if (d.toDateString() === n.toDateString()) return 'Today';
    if (d.toDateString() === y.toDateString()) return 'Yesterday';
    return d.toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' });
  }
  function stars(n) { return n ? new Array(n + 1).join('★') + new Array(6 - n).join('☆') : ''; }
  function renderHistory() {
    var root = clear($('vHistory'));
    var done = h('button', { type: 'button', class: 'btn', text: 'Done' });
    var del = h('button', { type: 'button', class: 'btn danger', text: 'Delete all shots' });
    del.disabled = !history.length;
    done.addEventListener('click', function () { show('Main'); });
    root.appendChild(h('div', { class: 'bar' }, [done, h('h2', { text: 'History' }), del]));
    var confirm = h('div', { class: 'confirm', role: 'alertdialog', 'aria-label': 'Confirm delete all shots', hidden: '' }, [
      h('p', { text: 'Delete all ' + history.length + ' saved shots from this browser? This cannot be undone.' })]);
    var yes = h('button', { type: 'button', class: 'btn danger', text: 'Delete all' }), no = h('button', { type: 'button', class: 'btn', text: 'Cancel' });
    confirm.appendChild(yes); confirm.appendChild(no);
    del.addEventListener('click', function () { confirm.hidden = false; no.focus(); });
    no.addEventListener('click', function () { confirm.hidden = true; del.focus(); });
    yes.addEventListener('click', function () { history = []; ST.clearHistory(); if (run.phase === 'done') run = { phase: 'idle' }; renderHistory(); announce('All shots deleted.'); });
    root.appendChild(confirm);
    if (!history.length) {
      root.appendChild(h('div', { class: 'list empty' }, [h('b', { text: 'No shots yet' }), 'Shots are saved automatically when they finish.']));
      return;
    }
    var lastDay = null, list = null;
    history.forEach(function (s) {
      var d = dayLabel(s.at);
      if (d !== lastDay) { root.appendChild(h('p', { class: 'day', text: d })); list = h('div', { class: 'list', role: 'list' }); root.appendChild(list); lastDay = d; }
      var note = s.endedBy === 'stopped' ? ' · Stopped early' : '';
      var time = new Date(s.at).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' });
      var b = h('button', { type: 'button', class: 'main', 'aria-label': s.profileName + ', ' + time + ', ' + f1(s.seconds) + ' seconds, ' + f1(s.weight) + ' grams, grind ' + s.grindUm +
        ' micrometres' + (s.rating.overall ? ', rated ' + s.rating.overall + ' of 5' : '') }, [
        h('b', { text: s.profileName }),
        h('small', { text: f0(s.dose) + ' g → ' + f1(s.weight) + ' g · 1:' + f1(s.weight / s.dose) + ' · ' + f1(s.seconds) + ' s' }),
        h('small', { text: s.grindUm + ' µm · ' + time + note })]);
      b.addEventListener('click', function () { openDetail(s.id, 'History'); });
      list.appendChild(h('div', { class: 'item', role: 'listitem' }, [b, h('span', { class: 'stars', 'aria-hidden': 'true', text: stars(s.rating.overall) })]));
    });
  }
  function openDetail(id, from) {
    var s = history.filter(function (x) { return x.id === id; })[0]; if (!s) return;
    backTo = from; show('Detail'); renderDetail(s);
  }
  function ratingText(v, neg, pos) {
    if (v === null || v === undefined) return 'Not rated';
    if (v === 0) return 'Just right';
    var side = (v < 0 ? neg : pos).toLowerCase();
    return Math.abs(v) === 2 ? 'Very ' + side : 'A little ' + side;
  }
  function renderDetail(s) {
    var root = clear($('vDetail'));
    var back = h('button', { type: 'button', class: 'btn', text: backTo === 'History' ? 'History' : 'Back', 'aria-label': 'Back' });
    back.addEventListener('click', function () { show(backTo); });
    root.appendChild(h('div', { class: 'bar' }, [back, h('h2', { text: s.profileName })]));
    var svg = svgEl(), box = h('div', { class: 'chartbox' }, [svg]), legend = h('p', { class: 'legend' });
    svg.setAttribute('aria-label', 'Chart of this shot: ' + f1(s.seconds) + ' seconds, ' + f1(s.weight) + ' grams.');
    legendInto(legend, false);
    root.appendChild(h('div', { class: 'card' }, [box, legend]));
    box.style.height = '260px';
    root.appendChild(h('div', { class: 'sec' }, [h('h3', { text: 'Shot' }), h('p', { class: 'stats' }, [
      h('span', {}, ['Time ', h('b', { text: f1(s.seconds) + ' s' })]), h('span', {}, ['Yield ', h('b', { text: f1(s.weight) + ' g' })]),
      h('span', {}, ['Ratio ', h('b', { text: '1:' + f1(s.weight / s.dose) })]), h('span', {}, ['Dose ', h('b', { text: f1(s.dose) + ' g' })]),
      h('span', {}, ['Grind ', h('b', { text: s.grindUm + ' µm' })])]), s.endedBy === 'stopped' ? h('p', { class: 'cap2', text: 'Stopped early' }) : null]));
    var taste = h('div', { class: 'sec' }, [h('h3', { text: 'Taste' })]);
    function persistRating() { ST.saveHistory(history); }
    AXES.forEach(function (ax) {
      var key = ax[0], neg = ax[2], pos = ax[3], val = h('span', { class: 'val', 'aria-live': 'polite' });
      var group = h('div', { class: 'steps5', role: 'group', 'aria-label': ax[1] + ' from ' + neg + ' to ' + pos + ', the middle is just right' });
      group.appendChild(h('span', { class: 'end', text: neg }));
      var btns = [-2, -1, 0, 1, 2].map(function (n) {
        var b = h('button', { type: 'button', class: 'pick' + (n === 0 ? ' mid' : ''), text: n > 0 ? '+' + n : String(n), 'aria-label': ax[1] + ': ' + ratingText(n, neg, pos), 'aria-pressed': 'false' });
        b.addEventListener('click', function () { s.rating[key] = s.rating[key] === n ? null : n; sync(); persistRating(); });
        group.appendChild(b); return b;
      });
      group.appendChild(h('span', { class: 'end r', text: pos }));
      var sync = function () {
        btns.forEach(function (b, i) { b.setAttribute('aria-pressed', s.rating[key] === i - 2 ? 'true' : 'false'); });
        val.textContent = ratingText(s.rating[key], neg, pos);
      };
      sync();
      taste.appendChild(h('div', { class: 'axis' }, [h('span', { class: 't', text: ax[1] }), group, val]));
    });
    var ov = h('div', { class: 'steps5', role: 'group', 'aria-label': 'Overall, out of 5' }), ovVal = h('span', { class: 'val', 'aria-live': 'polite' });
    var sb = [1, 2, 3, 4, 5].map(function (n) {
      var b = h('button', { type: 'button', class: 'starbtn', text: '★', 'aria-label': n + ' of 5', 'aria-pressed': 'false' });
      b.addEventListener('click', function () { s.rating.overall = s.rating.overall === n ? null : n; syncOv(); persistRating(); });
      ov.appendChild(b); return b;
    });
    var syncOv = function () {
      sb.forEach(function (b, i) { var on = s.rating.overall !== null && i < s.rating.overall; b.classList.toggle('on', on); b.setAttribute('aria-pressed', s.rating.overall === i + 1 ? 'true' : 'false'); });
      ovVal.textContent = s.rating.overall ? s.rating.overall + ' of 5' : 'Not rated';
    };
    syncOv();
    taste.appendChild(h('div', { class: 'axis' }, [h('span', { class: 't', text: 'Overall' }), ov, ovVal]));
    taste.appendChild(h('p', { class: 'cap2', text: 'Each slider is how far off the shot was, not how much of that taste it had. The middle means it was just right.' }));
    root.appendChild(taste);
    detailDraw = function () {
      CH.drawLive(svg, { width: box.clientWidth, height: box.clientHeight, xMax: Math.max(30, Math.ceil((s.samples.length ? s.samples[s.samples.length - 1].t : 30) / 5) * 5),
        plan: null, samples: s.samples, upTo: 1e9, ghost: null, marker: null });
    };
    detailDraw();
  }

  // ---------- free run ----------
  function openFree() {
    if (running()) return;
    show('Free');
    var root = clear($('vFree')), p = cur();
    fr = { sim: null, on: false, setpoint: 6, samples: [], sp: [], timer: null, last: 0, stoppedAt: 0, t: 0, dose: doseG, grindUm: grindUm };
    var close = h('button', { type: 'button', class: 'btn', text: 'Close', 'aria-label': 'Close free run' });
    var prog = h('span', { class: 'prog' }, [h('span', { text: '0 s / 60 s' }), h('i', {}, [h('b')])]);
    var bar = h('div', { class: 'card fbar' }, [close, h('h2', { text: 'Free run' }), h('span', { class: 'chip', text: 'PRESSURE', title: 'This demo drives the pump by pressure only' }), prog]);
    var tiles = h('div', { class: 'card ftiles' }, [h('div', { class: 'tiles', role: 'group', 'aria-label': 'Live readings' })]), tl = {};
    [['sp', 'Setpoint', 'bar'], ['p', 'Pressure', 'bar'], ['f', 'Pump flow', 'mL/s'], ['c', 'In the cup', 'g']].forEach(function (x) {
      tl[x[0]] = h('span', { text: '0.0' });
      tiles.firstChild.appendChild(h('div', { class: 'tile' }, [h('span', { class: 'k', text: x[1] }), h('span', { class: 'v' }, [tl[x[0]], h('small', { text: ' ' + x[2] })])]));
    });
    tl.sp.parentNode.style.color = 'var(--s-press)';
    var csvg = svgEl(), cbox = h('div', { class: 'chartbox' }, [csvg]), leg = h('p', { class: 'legend' });
    csvg.setAttribute('aria-label', 'Free run chart: pressure, pump flow, and flow into the cup over time.');
    legendInto(leg, false);
    var chartCard = h('div', { class: 'card fchart' }, [cbox, leg]);
    var startB = h('button', { type: 'button', class: 'start', 'aria-label': 'Start free run. Press and hold for about half a second.' }, [
      h('span', { class: 'fill', 'aria-hidden': 'true' }), h('span', { class: 'lbl', text: 'Start' }), h('span', { class: 'hold', text: 'HOLD' })]);
    var stopB = h('button', { type: 'button', class: 'stop', text: 'STOP', 'aria-label': 'Stop the pump' }); stopB.disabled = true;
    var sval = h('span', { class: 'setpoint', text: '6.0' });
    var vs = h('div', { class: 'vslider', role: 'slider', tabindex: '0', 'aria-label': 'Pressure setpoint in bar', 'aria-orientation': 'vertical', 'aria-valuemin': 0, 'aria-valuemax': 12 });
    var vf = h('i', { class: 'vf' }), vh = h('i', { class: 'vh' }); vs.appendChild(vf); vs.appendChild(vh);
    [0, 3, 6, 9, 12].forEach(function (v) { var t = h('span', { class: 'vt', text: String(v) }); t.style.bottom = (v / 12 * 100) + '%'; if (v === 12) t.style.transform = 'translateY(100%)'; if (v === 0) t.style.transform = 'none'; vs.appendChild(t); });
    var slider = h('div', { class: 'card slidercard' }, [sval, h('small', { text: 'bar', style: 'color:var(--ink-3);margin-top:-4px' }), vs]);
    root.appendChild(h('div', { class: 'free' }, [bar, tiles, chartCard, h('div', { class: 'fstop' }, [startB, stopB]), slider]));
    function setSp(v) {
      fr.setpoint = clamp(Math.round(v * 10) / 10, 0, 12); sval.textContent = f1(fr.setpoint); tl.sp.textContent = f1(fr.setpoint);
      vf.style.height = (fr.setpoint / 12 * 100) + '%'; vh.style.bottom = (fr.setpoint / 12 * 100) + '%';
      vs.setAttribute('aria-valuenow', fr.setpoint); vs.setAttribute('aria-valuetext', f1(fr.setpoint) + ' bar');
    }
    function spAt(y) { var r = vs.getBoundingClientRect(); return (1 - clamp((y - r.top) / r.height, 0, 1)) * 12; }
    vs.addEventListener('pointerdown', function (e) { vs.setPointerCapture(e.pointerId); vs.focus(); setSp(spAt(e.clientY)); e.preventDefault(); });
    vs.addEventListener('pointermove', function (e) { if (vs.hasPointerCapture && vs.hasPointerCapture(e.pointerId)) setSp(spAt(e.clientY)); });
    vs.addEventListener('keydown', function (e) {
      if (e.key === 'Home') { setSp(0); e.preventDefault(); return; }
      if (e.key === 'End') { setSp(12); e.preventDefault(); return; }
      var d = { ArrowUp: 0.5, ArrowRight: 0.5, ArrowDown: -0.5, ArrowLeft: -0.5, PageUp: 2, PageDown: -2 }[e.key];
      if (!d) return; e.preventDefault(); setSp(fr.setpoint + d * (e.shiftKey && Math.abs(d) < 1 ? 2 : 1));
    });
    setSp(6);
    function draw() {
      var last = fr.samples.length ? fr.samples[fr.samples.length - 1] : null;
      CH.drawLive(csvg, { width: cbox.clientWidth, height: cbox.clientHeight, xMax: 60, plan: null, samples: fr.samples, upTo: 1e9, ghost: null, marker: null, setpoints: fr.sp });
      if (last) { tl.p.textContent = f1(last.pressure); tl.f.textContent = f1(last.pumpFlow); tl.c.textContent = f1(last.weight); }
      var secs = Math.floor(fr.on ? fr.t : fr.stoppedAt);
      prog.firstChild.textContent = secs + ' s / 60 s'; prog.style.setProperty('--p', Math.min(1, secs / 60));
    }
    function loop() {
      var now = performance.now(), dt = Math.min(0.25, (now - fr.last) / 1000); fr.last = now;
      var s = fr.sim.advance(dt, fr.setpoint, fr.on);
      if (fr.on) fr.t = s.t;
      if (!fr.samples.length || s.t - fr.samples[fr.samples.length - 1].t >= 0.1 - 1e-9) { fr.samples.push(s); fr.sp.push({ t: s.t, v: fr.on ? fr.setpoint : 0 }); }
      if (fr.on && s.t >= 60) stopFree();
      if (!fr.on && s.t - fr.stoppedAt > 6) { clearInterval(fr.timer); fr.timer = null; }
      draw();
    }
    function startFree() {
      if (fr.on) return;
      clearInterval(fr.timer);
      fr.sim = new S.FreeRun({ dose: fr.dose, grindUm: fr.grindUm }); fr.samples = []; fr.sp = []; fr.on = true; fr.t = 0; fr.stoppedAt = 0; fr.last = performance.now();
      startB.hidden = true; stopB.disabled = false; stopB.focus();
      fr.timer = setInterval(loop, 50); announce('Free run started.');
    }
    function stopFree() {
      if (!fr.on) return;
      fr.on = false; fr.stoppedAt = fr.sim.t; startB.hidden = false; stopB.disabled = true; announce('Free run stopped.');
    }
    bindHold(startB, startFree);
    stopB.addEventListener('click', stopFree);
    close.addEventListener('click', function () { clearInterval(fr.timer); fr.on = false; show('Main'); });
    freeDraw = draw; draw(); startB.focus();
  }

  // ---------- wiring ----------
  $('manageBtn').addEventListener('click', function () { if (!running()) show('Profiles'); });
  $('historyBtn').addEventListener('click', function () { if (!running()) show('History'); });
  $('freeBtn').addEventListener('click', openFree);
  $('stopBtn').addEventListener('click', function () { if (running()) finishShot(true); });
  $('resetBtn').addEventListener('click', resetRun);
  $('tareBtn').addEventListener('click', function () {
    var b = $('tareBtn'); b.textContent = 'Zeroed'; setTimeout(function () { b.textContent = 'Tare'; }, 1200); announce('Scale zeroed. This is a pretend scale.');
  });
  Array.prototype.forEach.call(document.querySelectorAll('.speed button'), function (b) {
    b.addEventListener('click', function () {
      var next = Number(b.getAttribute('data-speed'));
      if (running()) run.t0 = performance.now() - (run.t / next) * 1000; // keep the shot where it is
      speed = next; renderSpeed();
    });
  });
  bindHold($('startBtn'), startShot);
  window.addEventListener('resize', function () { renderChart(); if (detailDraw && screen === 'Detail') detailDraw(); if (freeDraw && screen === 'Free') freeDraw(); });
  if (window.ResizeObserver) new ResizeObserver(function () { if (screen === 'Main') renderChart(); }).observe($('chartBox'));
  window.addEventListener('pagehide', function () { clearInterval(timer); if (fr && fr.timer) clearInterval(fr.timer); });

  legendInto($('legend'), true); renderSpeed(); renderAll();
})();
