// The throwing in Zoë's yard (KEV-430): our own small engine, tossbox (KEV-571), set up for the game.
import { createYard as emptyYard, type Moment, type Thing, type Toss as Throw } from 'tossbox';

export { outline, type Moment } from 'tossbox';

const GRAVITY = 14;
export type Body = Thing;

export function createYard() {
  const yard = emptyYard({ gravity: GRAVITY });
  return {
    /** The fence, just outside the view. */
    build(halfW: number, back: number, front: number) { yard.walls({ left: -halfW, right: halfW, back, front }); },
    toss: (t: Throw): Body => yard.toss(t),
    remove(body: Body) { yard.remove(body); },
    /** Moves everything on by `dt` seconds, however often the screen draws. */
    step(dt: number) { yard.step(dt); },
    /** Where a throw will go from here, until it lies still. */
    lookAhead: (body: Body): Moment[] => yard.lookAhead(body, { seconds: 9 }),
  };
}

interface Dog {
  /** Where her mouth is now, and how high. */
  x: number; z: number; mouth: number;
  /** How fast she runs, with a little to spare. */
  speed: number;
  /** Whether she would catch this one in the air. */
  catches: boolean;
  /** Below this it is on the ground, ready to pick up. */
  low: number;
}
/** The first moment in a throw when she can be there and take it: out of the air, or once it has nearly stopped. If none, where it ends. */
export function readThrow(path: Moment[], ago: number, dog: Dog): Moment {
  for (const [i, m] of path.entries()) {
    const left = m.time - ago, { x, y, z } = m.position;
    if (left < 0 || Math.hypot(x - dog.x, z - dog.z) > dog.speed * left) continue;
    const falling = i > 0 && path[i - 1].position.y > y;
    if (dog.catches && falling && y > 0.3 && Math.abs(y - dog.mouth) < 0.3) return m;
    if (m.speed < 1.2 && y < dog.low) return m;
  }
  return path[path.length - 1];
}
