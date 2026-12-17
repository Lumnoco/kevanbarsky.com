/* Exact Extract web designer: profile JSON export/import and autosave. KEV-543.
 * Import is defensive: anything that is not a plain profile object is rejected
 * with a plain-words reason; numbers are coerced but never silently clamped, so
 * out-of-range values surface through the same validation as hand edits. */
(function (g) {
  'use strict';
  var EE = g.EE = g.EE || {};
  var FORMAT = 'exact-extract-profile', VERSION = 1, KEY = 'exact-extract-web-v1';

  function toDoc(state) {
    return { format: FORMAT, version: VERSION, profile: state.recipe, shot: state.shot };
  }
  function num(v, d) { var n = typeof v === 'string' && v.trim() !== '' ? Number(v) : v; return typeof n === 'number' ? n : d; }
  function sanitizeRecipe(p) {
    var C = EE.curve;
    var stages = Array.isArray(p.stages) ? p.stages : [];
    if (stages.length > 64) throw new Error('This file has ' + stages.length + ' stages; a profile holds at most ' + C.LAYOUT.maxStages + '.');
    return C.makeRecipe({
      name: typeof p.name === 'string' ? p.name.slice(0, 60) : '',
      weight: num(p.weight, 36),
      stages: stages.map(function (s) {
        s = s && typeof s === 'object' ? s : {};
        return { time: num(s.time, 0), bar: num(s.bar, 0), flow: num(s.flow, 0),
          awaitTime: num(s.awaitTime, 0), priority: num(s.priority, 0) };
      })
    });
  }
  function sanitizeShot(s, recipe) {
    s = s && typeof s === 'object' ? s : {};
    return { dose: clamp(num(s.dose, 18), 5, 30), grind: clamp(num(s.grind, 0.5), 0, 1),
      target: clamp(num(s.target, recipe.weight || 36), 1, 200) };
  }
  function clamp(x, a, b) { return isFinite(x) ? Math.min(b, Math.max(a, x)) : a; }

  // text -> {recipe, shot}; throws Error with a plain message.
  function parse(text) {
    var doc;
    try { doc = JSON.parse(text); } catch (e) { throw new Error('That file is not valid JSON.'); }
    if (!doc || typeof doc !== 'object' || doc.format !== FORMAT)
      throw new Error('That file is not an Exact Extract profile (missing format "' + FORMAT + '").');
    if (doc.version !== VERSION) throw new Error('Unsupported profile version ' + doc.version + '.');
    if (!doc.profile || typeof doc.profile !== 'object') throw new Error('The file has no profile.');
    var recipe = sanitizeRecipe(doc.profile);
    return { recipe: recipe, shot: sanitizeShot(doc.shot, recipe) };
  }
  function serialize(state) { return JSON.stringify(toDoc(state), null, 2) + '\n'; }

  function save(state) { try { g.localStorage.setItem(KEY, serialize(state)); return true; } catch (e) { return false; } }
  function load() {
    try { var t = g.localStorage.getItem(KEY); return t ? parse(t) : null; } catch (e) { return null; }
  }

  // ---- Profile library (the list in the sidebar) ----
  var PROFILES_KEY = 'exact-extract-demo-profiles-v1', HISTORY_KEY = 'exact-extract-demo-history-v1';
  function str(v, d, n) { return typeof v === 'string' ? v.slice(0, n || 80) : d; }
  function sanitizeProfile(p, i) {
    p = p && typeof p === 'object' ? p : {};
    var stages = Array.isArray(p.stages) ? p.stages.slice(0, 64) : [];
    var base = sanitizeRecipe({ name: p.name, weight: p.weight, stages: stages });
    return {
      id: str(p.id, 'p' + i + '-' + Math.random().toString(36).slice(2, 7), 40),
      name: base.name || 'Untitled profile', bean: str(p.bean, '', 60),
      dose: clamp(num(p.dose, 18), 5, 30),
      grindUm: clamp(Math.round(num(p.grindUm, 180)), 130, 230),
      weight: base.weight, stages: base.stages
    };
  }
  function parseProfiles(text) {
    var arr; try { arr = JSON.parse(text); } catch (e) { return null; }
    if (!Array.isArray(arr)) return null;
    var out = arr.filter(function (p) { return p && typeof p === 'object'; }).slice(0, 50).map(sanitizeProfile);
    return out.length ? out : null;
  }
  function seedProfiles() { return EE.presets.map(EE.presetProfile); }
  function loadProfiles() {
    try { var t = g.localStorage.getItem(PROFILES_KEY); var p = t && parseProfiles(t); if (p) return p; } catch (e) { /* private mode */ }
    return seedProfiles();
  }
  function saveProfiles(list) { try { g.localStorage.setItem(PROFILES_KEY, JSON.stringify(list)); return true; } catch (e) { return false; } }
  // The recipe the simulator and the curve checks use.
  function recipeOf(p) { return EE.curve.makeRecipe({ name: p.name, weight: p.weight, stages: p.stages }); }

  // ---- Shot history ----
  // A shot: {id, at (ms), profileId, profileName, grindUm, dose, target, seconds,
  // weight, endedBy, samples: [{t,pressure,pumpFlow,flow,weight,temp}], rating}.
  var AXES = ['acidity', 'bitterness', 'sweetness', 'body'];
  function sanitizeRating(r) {
    r = r && typeof r === 'object' ? r : {};
    var out = { overall: null };
    AXES.forEach(function (k) { var v = num(r[k], null); out[k] = v !== null && v >= -2 && v <= 2 && Math.floor(v) === v ? v : null; });
    var o = num(r.overall, null);
    out.overall = o !== null && o >= 1 && o <= 5 && Math.floor(o) === o ? o : null;
    return out;
  }
  // Keeps every n-th sample (always the first and last) so a shot stays small.
  function downsample(samples, every) {
    var out = [];
    for (var i = 0; i < samples.length; i++) if (i % every === 0 || i === samples.length - 1) out.push(samples[i]);
    return out;
  }
  function sanitizeHistoryShot(s, i) {
    if (!s || typeof s !== 'object') return null;
    var samples = Array.isArray(s.samples) ? s.samples.filter(function (x) { return x && typeof x.t === 'number'; }).slice(0, 2000).map(function (x) {
      return { t: num(x.t, 0), pressure: num(x.pressure, 0), pumpFlow: num(x.pumpFlow, 0), flow: num(x.flow, 0),
        weight: num(x.weight, 0), temp: num(x.temp, 93) };
    }) : [];
    // An older save kept the grind as 0..1; turn it into a burr gap.
    var um = num(s.grindUm, null);
    if (um === null) { var gr = num(s.grind, null); um = gr === null ? 180 : 180 - (gr - 0.5) / 0.0155; }
    var last = samples.length ? samples[samples.length - 1] : null;
    return {
      id: str(s.id, 'h' + i + '-' + Math.random().toString(36).slice(2, 7), 40),
      at: num(s.at, 0), profileId: str(s.profileId, '', 40), profileName: str(s.profileName, 'Unknown profile', 80),
      grindUm: clamp(Math.round(um), 100, 260), dose: clamp(num(s.dose, 18), 1, 60), target: clamp(num(s.target, 36), 1, 300),
      seconds: num(s.seconds, last ? last.t : 0), weight: num(s.weight, last ? last.weight : 0),
      endedBy: str(s.endedBy, 'target', 12), samples: samples, rating: sanitizeRating(s.rating)
    };
  }
  // text -> array of shots, newest first. Never throws; bad entries are dropped.
  function parseHistory(text) {
    var arr; try { arr = JSON.parse(text); } catch (e) { return []; }
    if (!Array.isArray(arr)) return [];
    return arr.map(sanitizeHistoryShot).filter(Boolean).slice(0, 200).sort(function (a, b) { return b.at - a.at; });
  }
  function loadHistory() { try { var t = g.localStorage.getItem(HISTORY_KEY); return t ? parseHistory(t) : []; } catch (e) { return []; } }
  function saveHistory(list) {
    try { g.localStorage.setItem(HISTORY_KEY, JSON.stringify(list)); return true; }
    catch (e) {
      // Out of room: keep the newest half rather than losing the shot just pulled.
      try { g.localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, Math.ceil(list.length / 2)))); } catch (e2) { /* give up */ }
      return false;
    }
  }
  function clearHistory() { try { g.localStorage.removeItem(HISTORY_KEY); } catch (e) { /* ignore */ } }

  EE.store = { FORMAT: FORMAT, VERSION: VERSION, KEY: KEY, serialize: serialize, parse: parse, save: save, load: load,
    PROFILES_KEY: PROFILES_KEY, HISTORY_KEY: HISTORY_KEY, AXES: AXES,
    sanitizeProfile: sanitizeProfile, parseProfiles: parseProfiles, seedProfiles: seedProfiles, loadProfiles: loadProfiles,
    saveProfiles: saveProfiles, recipeOf: recipeOf,
    downsample: downsample, sanitizeShot: sanitizeHistoryShot, parseHistory: parseHistory, loadHistory: loadHistory,
    saveHistory: saveHistory, clearHistory: clearHistory };
  if (typeof module === 'object' && module.exports) module.exports = EE.store;
})(typeof globalThis !== 'undefined' ? globalThis : this);
