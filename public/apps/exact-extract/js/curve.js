/* Exact Extract web designer: the profile (curve) model, limits and validation.
 *
 * KEV-543. Mirrors the shape and guard rails of our Swift model in
 * Core/Sources/ExactExtractCore/BrewCurve.swift. A profile is a name, a target
 * yield and a list of stages; each stage holds either a pressure or a flow
 * target for some seconds, with an optional pause after it.
 * Limits are checked against tests/vectors/curve-encoding.json by web/tests/curve.test.mjs.
 *
 * Classic script (not an ES module) so the page works when opened from file://.
 * Loads as window.EE.curve in a browser and via require() in Node tests.
 */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {};

  var PRIORITY = { PRESSURE: 0, FLOW: 1 };
  var LIMITS = {
    bar: [0, 20], flow: [0, 20], time: [0, 65], awaitTime: [0, 65],
    weight: [0, 2000], priority: [0, 3],
    shotSeconds: 450
  };
  var LAYOUT = { maxStages: 18 };

  function CurveError(errors) {
    this.name = 'CurveError';
    this.errors = errors;
    this.message = errors.map(function (e) { return e.message; }).join(' ');
  }
  CurveError.prototype = Object.create(Error.prototype);

  function makeStage(o) {
    o = o || {};
    return {
      time: o.time === undefined ? 0 : o.time, bar: o.bar === undefined ? 0 : o.bar,
      flow: o.flow === undefined ? 0 : o.flow, awaitTime: o.awaitTime || 0,
      priority: o.priority === undefined ? PRIORITY.PRESSURE : o.priority
    };
  }
  // Unknown fields (for example from older saved profiles) are ignored.
  function makeRecipe(o) {
    o = o || {};
    return {
      name: typeof o.name === 'string' ? o.name : '',
      weight: o.weight === undefined ? 36 : o.weight,
      stages: (o.stages || []).map(makeStage)
    };
  }

  // ---- Validation, in plain words ----
  function fmt(n) { return String(Math.round(n * 1000) / 1000); }
  function rangeMsg(label, unit, r, v) {
    return label + ' must be between ' + r[0] + ' and ' + r[1] + (unit ? ' ' + unit : '') +
      ' (you entered ' + fmt(v) + ').';
  }
  function checkNum(errs, v, field, label, unit, range, whole) {
    if (typeof v !== 'number' || !isFinite(v)) {
      errs.push({ field: field, message: label + ' must be a number.' }); return;
    }
    if (v < range[0] || v > range[1]) { errs.push({ field: field, message: rangeMsg(label, unit, range, v) }); return; }
    if (whole && Math.floor(v) !== v) errs.push({ field: field, message: label + ' must be a whole number (you entered ' + fmt(v) + ').' });
  }

  function validate(curve) {
    var errs = [];
    checkNum(errs, curve.weight, 'weight', 'Target yield', 'g', LIMITS.weight, true);
    if (typeof curve.weight === 'number' && !(curve.weight > 0))
      errs.push({ field: 'weight', message: 'Target yield must be greater than 0.' });
    if (curve.stages.length > LAYOUT.maxStages)
      errs.push({ field: 'stages', message: 'A profile holds at most ' + LAYOUT.maxStages + ' stages (this one has ' + curve.stages.length + ').' });
    curve.stages.forEach(function (s, i) {
      var n = 'Stage ' + (i + 1) + ': ', p = 'stages[' + i + '].';
      checkNum(errs, s.time, p + 'time', n + 'duration', 's', LIMITS.time, true);
      checkNum(errs, s.awaitTime, p + 'awaitTime', n + 'pause', 's', LIMITS.awaitTime, true);
      checkNum(errs, s.flow, p + 'flow', n + 'flow', 'mL/s', LIMITS.flow);
      checkNum(errs, s.priority, p + 'priority', n + 'priority', '', LIMITS.priority, true);
      checkNum(errs, s.bar, p + 'bar', n + 'pressure', 'bar', LIMITS.bar);
    });
    return errs;
  }

  EE.curve = {
    PRIORITY: PRIORITY, LIMITS: LIMITS, LAYOUT: LAYOUT, CurveError: CurveError,
    makeStage: makeStage, makeRecipe: makeRecipe, validate: validate
  };
  if (typeof module === 'object' && module.exports) module.exports = EE.curve;
})(typeof globalThis !== 'undefined' ? globalThis : this);
