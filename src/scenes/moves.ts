// Each object's own animation on the Projects rows (KEV-557). Add one entry per object, keyed by the
// model's `name` in models.ts. src/scenes/lineup.ts does the rest: it starts a move when the pointer is on
// the object, stops it when the pointer leaves, draws only while something moves, and never starts one for
// people who ask for less motion.
import type * as THREE from 'three';

export interface Move {
  /** The pointer is on the object. */
  start(): void;
  /** The pointer left. Ease back to rest from here; don't jump. */
  stop(): void;
  /** Called every frame, `dt` seconds after the last one, until it returns false (= at rest, nothing left to draw). */
  update(dt: number): boolean;
}

/**
 * Called once, after the model loads and before it is first drawn.
 * `model`: what loadModels() returned; find moving parts with model.getObjectByName().
 * `stand`: holds the whole object. Its origin is on the line, under the object's middle, so rotation.y
 * turns the object where it stands and position.y lifts it (1 = the model's own metre, before scaling).
 */
export type MakeMove = (model: THREE.Group, stand: THREE.Group) => Move;

export const MOVES: Record<string, MakeMove> = {};
