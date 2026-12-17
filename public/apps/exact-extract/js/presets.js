/* Example profiles for the demo. KEV-543.
 * These are illustrative starting points written for this toy, not factory or
 * vendor profiles. Each stage targets pressure (priority 0) or flow (priority 1).
 * `shot` holds the recipe: dose (g), yield (g) and the grinder's burr gap in
 * micrometres. The starting grind is deliberately a little coarse so the first
 * pull runs fast and the visitor has something to dial in. */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {};
  function st(time, bar, awaitTime) { return { time: time, bar: bar, flow: 2, awaitTime: awaitTime || 0, priority: 0 }; }
  function fl(time, flow) { return { time: time, bar: 9, flow: flow, awaitTime: 0, priority: 1 }; }
  EE.presets = [
    { id: 'classic', name: 'Classic 9 bar', bean: 'Ethiopia washed', blurb: 'Short low-pressure soak, then a flat 9 bar.',
      shot: { dose: 18, grindUm: 180, target: 36 }, stages: [st(5, 3), st(40, 9)] },
    { id: 'decline', name: 'Slow preinfusion, declining', bean: 'Colombia washed', blurb: 'Gentle 2.5 bar fill, a 9 bar peak, then stepping down.',
      shot: { dose: 18, grindUm: 178, target: 40 }, stages: [st(10, 2.5), st(8, 9), st(10, 7.5), st(20, 6)] },
    { id: 'turbo', name: 'Turbo shot', bean: 'Kenya AA', blurb: 'Finer grind, lighter dose, fast constant flow, big ratio.',
      shot: { dose: 15, grindUm: 160, target: 45 }, stages: [st(3, 6), fl(40, 4.5)] },
    { id: 'bloom', name: 'Blooming', bean: 'Brazil natural', blurb: 'Soak at 2 bar, switch the pump off for a rest, then 8 bar.',
      shot: { dose: 18, grindUm: 190, target: 36 }, stages: [st(6, 2, 12), st(30, 8)] }
  ];
  EE.presetRecipe = function (p) {
    return EE.curve.makeRecipe({ name: p.name, weight: p.shot.target,
      stages: p.stages.map(function (s) { return Object.assign({}, s); }) });
  };
  // A library profile (see store.js) from an example.
  EE.presetProfile = function (p) {
    return { id: p.id, name: p.name, bean: p.bean, dose: p.shot.dose, grindUm: p.shot.grindUm,
      weight: p.shot.target, stages: p.stages.map(function (s) { return Object.assign({}, s); }) };
  };
  if (typeof module === 'object' && module.exports) module.exports = EE.presets;
})(typeof globalThis !== 'undefined' ? globalThis : this);
