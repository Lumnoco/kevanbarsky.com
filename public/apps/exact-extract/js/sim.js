/* Exact Extract web designer: illustrative shot simulator.
 *
 * KEV-543. NOT a measured model of any machine. It is a deliberately simple
 * puck: resistance rises as the puck wets, then erodes slowly; the pump follows
 * the stage's pressure target or flow target (whichever the stage's priority
 * selects) and the other quantity falls out of the physics.
 * The stop-at-weight controller is a port of Core/.../StopAtWeight.swift.
 *
 * Classic script; window.EE.sim in the browser, require() in Node tests.
 */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {};

  // ---- StopAtWeightController (StopAtWeight.swift) ----
  function StopAtWeight(target, opts) {
    opts = opts || {};
    this.target = target;
    this.systemLag = opts.systemLag === undefined ? 0.5 : opts.systemLag;
    this.ignoreBefore = opts.ignoreBefore === undefined ? 5 : opts.ignoreBefore;
    this.medianWindow = Math.max(1, opts.medianWindow || 3);
    this.minFlow = opts.minimumFlowForPrediction === undefined ? 0.2 : opts.minimumFlowForPrediction;
    this.maxFlow = opts.maximumPlausibleFlow === undefined ? 12 : opts.maximumPlausibleFlow;
    this.hasStopped = false; this.window = []; this.lastProjection = null; this.reason = null;
  }
  // -> null (keep pouring) or {type:'predicted', projected} | {type:'reached', weight}
  StopAtWeight.prototype.observe = function (weight, flow, elapsed) {
    if (this.hasStopped) return this.reason;
    this.window.push(weight);
    if (this.window.length > this.medianWindow) this.window.splice(0, this.window.length - this.medianWindow);
    var sorted = this.window.slice().sort(function (a, b) { return a - b; });
    var filtered = sorted[Math.floor(sorted.length / 2)];
    if (elapsed < this.ignoreBefore) { this.lastProjection = null; return null; }
    if (filtered >= this.target) return this._stop({ type: 'reached', weight: filtered });
    if (flow < this.minFlow || flow > this.maxFlow) { this.lastProjection = null; return null; }
    var projected = filtered + flow * this.systemLag;
    this.lastProjection = projected;
    if (projected >= this.target) return this._stop({ type: 'predicted', projected: projected });
    return null;
  };
  StopAtWeight.prototype._stop = function (r) { this.hasStopped = true; this.reason = r; return r; };

  // ---- Puck model constants (illustrative) ----
  var P = {
    // Physics step. 0.1 s made the pump's pressure loop overshoot on every
    // step (a sawtooth after each stage change); 0.01 s is smooth. KEV-543.
    dt: 0.01,
    sampleEvery: 0.1,      // s between recorded samples, a scale's ~10 Hz
    pumpMaxFlow: 7,        // mL/s the pump can push
    pumpGain: 2.5,
    pumpKi: 1.2,          // mL/s per bar of pressure error
    machineMaxBar: 12,     // safety clamp for flow-driven stages
    chamberC: 0.15,        // mL of compliance per bar above the puck
    absorb: 2.0,           // mL of water the grounds soak up per gram
    baseResistance: 3.9,   // bar per (mL/s) at medium grind, 18 g, fully wet
    grindSpan: 2.2,        // resistance scales by exp(span * (grind - 0.5))
    wetStart: 0.55,        // fraction of resistance when the puck is dry
    erosionPerSec: 0.0045, // resistance lost per second of flow
    erosionFloor: 0.7,
    soakTau: 7,            // s, how quickly dry grounds take on water
    cupLagTau: 0.8,        // s, drip travel from basket to cup
    maxShotSeconds: 120,
    stopLag: 1.2,          // s of flow the stop-at-weight prediction looks ahead (the cup lags the pump)
    // Brew temperature: steady at the setpoint, with a small dip when water
    // first flows (cold basket and puck), recovering over a few seconds.
    tempSet: 93.2, tempDip: 2.2, tempRise: 1.0, tempFall: 7,
    // Grinder: burr gap in micrometres. Finer (smaller) = more resistance.
    grindMidUm: 180, grindRangeUm: [130, 230], grindPerUm: 0.0155
  };

  // Burr gap (um) -> internal 0 (coarse)..1 (fine). Finer = larger.
  function grindFromUm(um) {
    var g = 0.5 + (P.grindMidUm - um) * P.grindPerUm;
    return Math.max(-0.5, Math.min(1.5, g));
  }
  // Brew temperature (deg C) a given number of seconds after the pump first ran.
  function brewTemp(flowSeconds) {
    if (flowSeconds <= 0) return P.tempSet;
    var dip = P.tempDip * (1 - Math.exp(-flowSeconds / P.tempRise)) * Math.exp(-flowSeconds / P.tempFall);
    return P.tempSet - dip;
  }

  // inputs: {dose g, grind 0 (coarse)..1 (fine), target g}
  // recipe: profile recipe. Returns {samples, stoppedAt, finalWeight, reason, endedBy}.
  function simulate(recipe, inputs) {
    var dose = inputs.dose, target = inputs.target;
    // grindUm (burr gap) wins over the older 0..1 grind value.
    var grind = typeof inputs.grindUm === 'number' ? grindFromUm(inputs.grindUm) : inputs.grind;
    var segs = plan(recipe);
    var planEnd = segs.length ? segs[segs.length - 1].end : 0;
    var rBase = P.baseResistance * Math.exp(P.grindSpan * (grind - 0.5)) * Math.pow(dose / 18, 1.5);
    var aSat = P.absorb * dose;
    var ctl = new StopAtWeight(target, { systemLag: P.stopLag });
    var t = 0, press = 0, absorbed = 0, flowTime = 0, cupFlow = 0, weight = 0;
    var integ = 0, lastSeg = null, pumpTime = 0;
    var stopped = false, stopAt = null, reason = null, endedBy = 'running', tail = 0;
    var samples = [], step = 0, perSample = Math.max(1, Math.round(P.sampleEvery / P.dt));
    while (t <= P.maxShotSeconds + 1e-9) {
      var seg = stopped ? null : segAt(segs, t);
      var pumpIn = 0;
      if (seg !== lastSeg) { integ = 0; lastSeg = seg; }
      if (seg && seg.pump) {
        if (seg.priority === 1) {
          pumpIn = Math.min(seg.flow, P.pumpMaxFlow) * Math.max(0, Math.min(1, (P.machineMaxBar - press) / 2));
        } else {
          // PI controller: the integral term removes the steady droop of a pure P loop.
          var err = seg.bar - press;
          var cmd = P.pumpGain * err + integ;
          pumpIn = Math.max(0, Math.min(P.pumpMaxFlow, cmd));
          if (cmd === pumpIn) integ = Math.max(0, Math.min(P.pumpMaxFlow, integ + P.pumpKi * err * P.dt));
        }
      }
      var wet = Math.min(1, absorbed / aSat);
      // Dry grounds soak water up first, at a pace set by the bed (time constant
      // soakTau), but never faster than the pump and chamber can supply.
      var toPuck = Math.min((aSat / P.soakTau) * (1 - wet), pumpIn + press * P.chamberC / P.dt);
      absorbed = Math.min(aSat, absorbed + toPuck * P.dt);
      var reff = rBase * (P.wetStart + (1 - P.wetStart) * wet) *
        Math.max(P.erosionFloor, 1 - P.erosionPerSec * flowTime);
      var out = wet > 0.5 ? press / reff : 0;     // coffee only exits once mostly wet
      press = Math.max(0, press + (pumpIn - toPuck - out) / P.chamberC * P.dt);
      cupFlow += (out - cupFlow) * (P.dt / P.cupLagTau);
      weight += cupFlow * P.dt;
      if (out > 0.05) flowTime += P.dt;
      if (pumpIn > 0.05) pumpTime += P.dt;
      if (step++ % perSample !== 0) { t += P.dt; if (stopped) tail += P.dt; continue; }
      var reading = Math.round(weight * 10) / 10; // scale resolution 0.1 g
      samples.push({ t: round2(t), pressure: round2(press), flow: round2(cupFlow),
        pumpFlow: round2(pumpIn), weight: reading, temp: round2(brewTemp(pumpTime)), stage: seg ? seg.index : -1 });
      if (!stopped) {
        var d = ctl.observe(reading, cupFlow, t);
        if (d) { stopped = true; stopAt = t; reason = d; endedBy = 'target'; }
        else if (t >= planEnd) { stopped = true; stopAt = t; endedBy = 'curve'; }
      } else {
        tail += P.dt;
        if (tail >= 6 || (press < 0.15 && cupFlow < 0.05)) break; // let the drips settle
      }
      t += P.dt;
    }
    if (endedBy === 'running') endedBy = 'timeout';
    return { samples: samples, stoppedAt: stopAt, finalWeight: samples[samples.length - 1].weight,
      reason: reason, endedBy: endedBy };
  }
  function round2(x) { return Math.round(x * 100) / 100; }

  // Stage list -> timeline segments. A pause after the last stage is ignored.
  function plan(recipe) {
    var out = [], t = 0;
    recipe.stages.forEach(function (s, i) {
      var last = i === recipe.stages.length - 1;
      if (s.time > 0) {
        out.push({ index: i, start: t, end: t + s.time, pump: true, priority: s.priority,
          bar: s.bar, flow: s.flow });
        t += s.time;
      }
      if (!last && s.awaitTime > 0) {
        out.push({ index: i, start: t, end: t + s.awaitTime, pump: false });
        t += s.awaitTime;
      }
    });
    return out;
  }
  function segAt(segs, t) {
    for (var i = 0; i < segs.length; i++) if (t >= segs[i].start && t < segs[i].end) return segs[i];
    return null;
  }


  // ---- Free run: the same puck, driven live by a pressure setpoint ----
  // inputs {dose, grindUm}. advance(seconds, setpointBar, pumpOn) steps the physics and
  // returns the newest sample {t, pressure, pumpFlow, flow, weight, temp}.
  function FreeRun(inputs) {
    var grind = typeof inputs.grindUm === 'number' ? grindFromUm(inputs.grindUm) : (inputs.grind === undefined ? 0.5 : inputs.grind);
    this.rBase = P.baseResistance * Math.exp(P.grindSpan * (grind - 0.5)) * Math.pow(inputs.dose / 18, 1.5);
    this.aSat = P.absorb * inputs.dose;
    this.t = 0; this.press = 0; this.absorbed = 0; this.flowTime = 0; this.cupFlow = 0; this.weight = 0;
    this.integ = 0; this.pumpTime = 0; this.pumpIn = 0; this.carry = 0;
  }
  FreeRun.prototype.advance = function (seconds, setpoint, pumpOn) {
    this.carry += seconds;
    while (this.carry >= P.dt) {
      this.carry -= P.dt;
      var pumpIn = 0;
      if (pumpOn) {
        var err = Math.min(setpoint, P.machineMaxBar) - this.press;
        var cmd = P.pumpGain * err + this.integ;
        pumpIn = Math.max(0, Math.min(P.pumpMaxFlow, cmd));
        if (cmd === pumpIn) this.integ = Math.max(0, Math.min(P.pumpMaxFlow, this.integ + P.pumpKi * err * P.dt));
      } else this.integ = 0;
      var wet = Math.min(1, this.absorbed / this.aSat);
      var toPuck = Math.min((this.aSat / P.soakTau) * (1 - wet), pumpIn + this.press * P.chamberC / P.dt);
      this.absorbed = Math.min(this.aSat, this.absorbed + toPuck * P.dt);
      var reff = this.rBase * (P.wetStart + (1 - P.wetStart) * wet) * Math.max(P.erosionFloor, 1 - P.erosionPerSec * this.flowTime);
      var out = wet > 0.5 ? this.press / reff : 0;
      this.press = Math.max(0, this.press + (pumpIn - toPuck - out) / P.chamberC * P.dt);
      this.cupFlow += (out - this.cupFlow) * (P.dt / P.cupLagTau);
      this.weight += this.cupFlow * P.dt;
      if (out > 0.05) this.flowTime += P.dt;
      if (pumpIn > 0.05) this.pumpTime += P.dt;
      this.pumpIn = pumpIn; this.t += P.dt;
    }
    return { t: round2(this.t), pressure: round2(this.press), pumpFlow: round2(this.pumpIn), flow: round2(this.cupFlow),
      weight: Math.round(this.weight * 10) / 10, temp: round2(brewTemp(this.pumpTime)) };
  };

  EE.sim = { FreeRun: FreeRun, StopAtWeight: StopAtWeight, simulate: simulate, plan: plan, PARAMS: P,
    grindFromUm: grindFromUm, brewTemp: brewTemp };
  if (typeof module === 'object' && module.exports) module.exports = EE.sim;
})(typeof globalThis !== 'undefined' ? globalThis : this);
