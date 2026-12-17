/* Exact Extract demo: the profile editor (chart with draggable points, stage
 * timeline, selected-stage fields). KEV-543. Moved from the old designer page.
 * mount(root, profile, {onChange, onDone}) edits `profile` in place:
 * {name, bean, dose, grindUm, weight, stages}. */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {}, C, LIM;

  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'class') e.className = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
  function r1(x) { return Math.round(x * 10) / 10; }

  function mount(root, profile, hooks) {
    C = EE.curve; LIM = C.LIMITS;
    var selected = profile.stages.length ? 0 : null, geo = null, drag = null, frozen = null;
    root.textContent = '';

    var nameIn = h('input', { type: 'text', id: 'ed-name', maxlength: 60, autocomplete: 'off' });
    var beanIn = h('input', { type: 'text', id: 'ed-bean', maxlength: 60, autocomplete: 'off' });
    nameIn.value = profile.name; beanIn.value = profile.bean || '';
    function recipeField(label, id, value, min, max, step, set) {
      var inp = h('input', { type: 'number', id: id, inputmode: 'decimal', min: min, max: max, step: step, 'data-field': id });
      inp.value = String(value);
      inp.addEventListener('input', function () { set(inp.value === '' ? NaN : Number(inp.value)); update(); });
      return h('label', { class: 'field' }, [label, inp]);
    }
    var bar = h('div', { class: 'bar' }, [
      h('button', { type: 'button', class: 'btn', id: 'ed-done', text: 'Done' }),
      h('h2', { text: 'Edit profile' })
    ]);
    bar.querySelector('button').addEventListener('click', function () { hooks.onDone(); });
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'chart'); svg.setAttribute('role', 'group'); svg.setAttribute('focusable', 'false');
    svg.setAttribute('aria-label', 'Profile chart: one point per stage. Drag a point, or focus it and use the arrow keys.');
    var timeline = h('div', { class: 'timeline', role: 'listbox', 'aria-label': 'Stages. Use the left and right arrow keys to choose one.', 'aria-orientation': 'horizontal' });
    var editorBox = h('div', { class: 'editor', role: 'group', 'aria-label': 'Selected stage' });
    var problems = h('div', { class: 'problems', role: 'status', 'aria-live': 'polite' });
    var addBtn = h('button', { type: 'button', class: 'btn', text: 'Add stage' });

    nameIn.addEventListener('input', function () { profile.name = nameIn.value; update(); });
    beanIn.addEventListener('input', function () { profile.bean = beanIn.value; update(); });
    addBtn.addEventListener('click', function () {
      var s = profile.stages, prev = s[s.length - 1];
      s.push(C.makeStage({ time: 10, bar: prev && isFinite(prev.bar) ? prev.bar : 9, flow: 2, priority: 0 }));
      selected = s.length - 1; update(true);
      var inp = editorBox.querySelector('input'); if (inp) inp.focus();
    });

    var wrapName = h('label', { class: 'field grow' }, ['Name', nameIn]);
    var wrapBean = h('label', { class: 'field grow' }, ['Beans', beanIn]);
    var sec1 = h('div', { class: 'sec' }, [
      h('div', { class: 'row', style: 'margin-top:0' }, [wrapName, wrapBean]),
      h('div', { class: 'row' }, [
        recipeField('Dose (g)', 'ed-dose', profile.dose, 5, 30, 0.5, function (v) { profile.dose = v; }),
        recipeField('Yield (g)', 'ed-weight', profile.weight, 1, 200, 1, function (v) { profile.weight = v; }),
        recipeField('Grind (µm)', 'ed-grind', profile.grindUm, 130, 230, 1, function (v) { profile.grindUm = v; })
      ])
    ]);
    var chartBox = h('div', { class: 'editor-chart' }, [svg]);
    var legend = h('p', { class: 'hint', text: 'Drag a point, or focus it and use the arrow keys (up/down: target, left/right: duration; Shift for bigger steps). Green stages hold a pressure, blue stages hold a flow.' });
    var sec2 = h('div', { class: 'sec' }, [h('h3', { text: 'Stages' }), chartBox, legend, timeline, editorBox,
      h('div', { class: 'row' }, [addBtn]), problems]);
    root.appendChild(bar); root.appendChild(sec1); root.appendChild(sec2);

    function stageStart(i) {
      var t = 0;
      for (var j = 0; j < i; j++) t += profile.stages[j].time + profile.stages[j].awaitTime;
      return t;
    }
    function update(table) {
      var n = profile.stages.length;
      selected = !n ? null : selected === null ? 0 : clamp(selected, 0, n - 1);
      buildTimeline(); if (table) buildEditor();
      drawChart(); showProblems();
      hooks.onChange();
    }
    function drawChart() {
      var plan = EE.sim.plan(profile);
      geo = EE.chart.drawProfile(svg, profile, plan, { selected: selected, xMax: frozen && frozen.xMax, yMax: frozen && frozen.yMax });
    }
    function segTarget(s) { return s.priority === 1 ? r1(s.flow) + ' mL/s' : r1(s.bar) + ' bar'; }
    function segLabel(s, i) {
      return 'Stage ' + (i + 1) + ': holds ' + (s.priority === 1 ? 'flow' : 'pressure') + ' at ' + segTarget(s) + ' for ' + s.time + ' seconds' +
        (s.awaitTime > 0 ? ', then pauses ' + s.awaitTime + ' seconds' : '');
    }
    function fillSeg(b, s, i) {
      b.style.flex = Math.max(1, isFinite(s.time) ? s.time : 1) + ' 1 0';
      b.style.setProperty('--c', s.priority === 1 ? 'var(--s-flow)' : 'var(--s-press)');
      b.setAttribute('aria-selected', i === selected ? 'true' : 'false');
      b.tabIndex = i === selected ? 0 : -1;
      b.setAttribute('aria-label', segLabel(s, i));
      b.textContent = '';
      b.appendChild(h('span', { class: 'n', text: String(i + 1) }));
      b.appendChild(h('span', { class: 't', text: segTarget(s) }));
      b.appendChild(h('span', { class: 'd', text: s.time + ' s' + (s.awaitTime > 0 ? ' + ' + s.awaitTime + ' s pause' : '') }));
    }
    function buildTimeline() {
      var st = profile.stages;
      if (timeline.children.length !== st.length) {
        timeline.textContent = '';
        st.forEach(function (s, i) {
          var b = h('button', { type: 'button', class: 'seg', role: 'option' });
          b.addEventListener('click', function () { selectStage(i, false); });
          b.addEventListener('keydown', function (e) {
            var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : e.key === 'Home' ? -99 : e.key === 'End' ? 99 : 0;
            if (!d) return;
            e.preventDefault();
            selectStage(clamp(Math.abs(d) === 99 ? (d < 0 ? 0 : st.length - 1) : i + d, 0, st.length - 1), true);
          });
          timeline.appendChild(b);
        });
      }
      st.forEach(function (s, i) { fillSeg(timeline.children[i], s, i); });
    }
    function selectStage(i, focus) {
      selected = i; buildTimeline(); buildEditor(); drawChart();
      if (focus) timeline.children[i].focus();
    }
    function numField(label, field, value, opts) {
      var input = h('input', { id: 'f-' + field.replace(/[^a-z0-9]/gi, '-'), type: 'number', inputmode: 'decimal', step: opts.step, min: opts.min, max: opts.max, 'data-field': field });
      input.value = isFinite(value) ? String(value) : '';
      input.addEventListener('input', function () { opts.set(input.value === '' ? NaN : Number(input.value)); update(); });
      return h('label', { class: 'field' }, [label, input]);
    }
    function act(label, text, disabled, fn) {
      var b = h('button', { type: 'button', 'aria-label': label, title: label, text: text });
      b.disabled = disabled; b.addEventListener('click', fn); return b;
    }
    function swap(a, b) { var s = profile.stages; var t = s[a]; s[a] = s[b]; s[b] = t; selected = b; update(true); }
    function buildEditor() {
      editorBox.textContent = '';
      var st = profile.stages, i = selected;
      addBtn.disabled = st.length >= C.LAYOUT.maxStages;
      if (i === null) { editorBox.appendChild(h('p', { class: 'none', text: 'No stages yet. Add one to start.' })); return; }
      var s = st[i], last = i === st.length - 1, p = 'stages[' + i + ']', flow = s.priority === 1;
      var sel = h('select', { id: 'ed-prio' });
      [[0, 'Pressure'], [1, 'Flow']].forEach(function (o) { sel.appendChild(h('option', { value: o[0], text: o[1] })); });
      if (s.priority > 1 || s.priority < 0 || s.priority !== Math.floor(s.priority)) sel.appendChild(h('option', { value: s.priority, text: 'Priority ' + s.priority + ' (effect unknown)' }));
      sel.value = String(s.priority);
      sel.addEventListener('change', function () { s.priority = Number(sel.value); update(true); document.getElementById('ed-prio').focus(); });
      editorBox.appendChild(h('p', { class: 'ttl', text: 'Stage ' + (i + 1) + ' of ' + st.length }));
      editorBox.appendChild(h('label', { class: 'field' }, ['Holds', sel]));
      editorBox.appendChild(flow
        ? numField('Target (mL/s)', p + '.flow', s.flow, { step: 0.1, min: 0, max: LIM.flow[1], set: function (v) { s.flow = v; } })
        : numField('Target (bar)', p + '.bar', s.bar, { step: 0.1, min: 0, max: LIM.bar[1], set: function (v) { s.bar = v; } }));
      editorBox.appendChild(numField('Duration (s)', p + '.time', s.time, { step: 1, min: 0, max: LIM.time[1], set: function (v) { s.time = v; } }));
      if (!last) editorBox.appendChild(numField('Pause after (s)', p + '.awaitTime', s.awaitTime, { step: 1, min: 0, max: LIM.awaitTime[1], set: function (v) { s.awaitTime = v; } }));
      editorBox.appendChild(h('span', { class: 'acts' }, [
        act('Move stage ' + (i + 1) + ' earlier', '←', i === 0, function () { swap(i, i - 1); }),
        act('Move stage ' + (i + 1) + ' later', '→', last, function () { swap(i, i + 1); }),
        act('Delete stage ' + (i + 1), '✕', false, function () { st.splice(i, 1); selected = clamp(i, 0, st.length - 1); update(true); })
      ]));
    }
    function showProblems() {
      problems.textContent = '';
      var errs = C.validate(profile).filter(function (e) { return e.field !== 'weight' || true; }), warns = [];
      var plan = EE.sim.plan(profile), total = plan.reduce(function (m, s) { return Math.max(m, s.end); }, 0);
      if (!(profile.dose >= 5 && profile.dose <= 30)) errs.push({ field: 'ed-dose', message: 'Dose must be between 5 and 30 g.' });
      if (!(profile.grindUm >= 130 && profile.grindUm <= 230)) errs.push({ field: 'ed-grind', message: 'Grind must be between 130 and 230 µm.' });
      if (!profile.stages.length) warns.push('This profile has no stages. There is nothing to run.');
      if (total > LIM.shotSeconds) warns.push('The stages add up to ' + total + ' s. The machine cuts every shot off at ' + LIM.shotSeconds + ' s.');
      if (profile.stages.some(function (s) { return s.priority > 1; })) warns.push('A stage uses priority 2 or 3, which the simulator treats as pressure.');
      var bad = {}; errs.forEach(function (e) { bad[e.field] = 1; });
      Array.prototype.forEach.call(root.querySelectorAll('[data-field]'), function (inp) {
        var f = inp.getAttribute('data-field');
        var key = f === 'ed-weight' ? 'weight' : f;
        if (bad[key]) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid');
      });
      if (errs.length) {
        var ul = h('ul', { class: 'err' }); errs.forEach(function (e) { ul.appendChild(h('li', { text: e.message })); });
        problems.appendChild(h('p', { class: 'err', text: errs.length === 1 ? 'One thing to fix before you can pull a shot:' : errs.length + ' things to fix before you can pull a shot:' }));
        problems.appendChild(ul);
      } else problems.appendChild(h('p', { class: 'ok', text: 'Looks good. Changes save automatically in this browser.' }));
      if (warns.length) { var wl = h('ul', { class: 'note' }); warns.forEach(function (w) { wl.appendChild(h('li', { text: w })); }); problems.appendChild(wl); }
    }

    // chart interaction
    function applyPoint(i, t, v) {
      var s = profile.stages[i];
      s.time = clamp(Math.round(t - stageStart(i)), 0, LIM.time[1]);
      var val = clamp(r1(v), 0, s.priority === 1 ? LIM.flow[1] : LIM.bar[1]);
      if (s.priority === 1) s.flow = val; else s.bar = val;
    }
    svg.addEventListener('pointerdown', function (e) {
      var t = e.target.closest && e.target.closest('[data-stage]');
      if (!t || t.getAttribute('data-stage') === null) return;
      drag = Number(t.getAttribute('data-stage')); selected = drag;
      frozen = { xMax: geo.c.xMax, yMax: geo.c.yMax };
      svg.setPointerCapture(e.pointerId); e.preventDefault();
    });
    svg.addEventListener('pointermove', function (e) {
      if (drag === null) return;
      var d = EE.chart.toData(svg, geo, e.clientX, e.clientY);
      applyPoint(drag, d.t, d.v); update(true);
    });
    function endDrag() { if (drag !== null) { drag = null; frozen = null; update(true); } }
    svg.addEventListener('pointerup', endDrag); svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('keydown', function (e) {
      var gEl = e.target.closest && e.target.closest('g.handle'); if (!gEl) return;
      var i = Number(gEl.getAttribute('data-stage')), s = profile.stages[i], big = e.shiftKey, key = e.key;
      var key2dv = { ArrowUp: 1, ArrowDown: -1 }, dt = { ArrowRight: 1, ArrowLeft: -1 };
      if (!(key in key2dv) && !(key in dt)) return;
      e.preventDefault(); selected = i;
      if (key in key2dv) {
        var f = s.priority === 1 ? 'flow' : 'bar';
        s[f] = clamp(r1((isFinite(s[f]) ? s[f] : 0) + key2dv[key] * (big ? 1 : 0.1)), 0, LIM[f][1]);
      } else s.time = clamp((isFinite(s.time) ? s.time : 0) + dt[key] * (big ? 5 : 1), 0, LIM.time[1]);
      update(true);
      var again = svg.querySelector('g.handle[data-stage="' + i + '"]'); if (again) again.focus();
    });
    svg.addEventListener('focusin', function (e) {
      var gg = e.target.closest && e.target.closest('g.handle');
      if (gg) { var n = Number(gg.getAttribute('data-stage')); if (n !== selected) { selected = n; buildTimeline(); buildEditor(); } }
    });

    buildTimeline(); buildEditor(); drawChart(); showProblems();
  }

  EE.editor = { mount: mount };
})(typeof globalThis !== 'undefined' ? globalThis : this);
