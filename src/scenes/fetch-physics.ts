// The throwing in Zoë's yard (KEV-430): our own small engine, tossbox (KEV-571), set up for the game.
import { createYard as emptyYard, type Box, type Toss as Throw } from 'tossbox';

export const GRAVITY = 14;
export type Body = Box;
export type Toss = Required<Throw>;

export function createYard() {
  const yard = emptyYard({ gravity: GRAVITY });
  return {
    /** The fence, just outside the view. */
    build(halfW: number, back: number, front: number) { yard.walls({ left: -halfW, right: halfW, back, front }); },
    toss: (t: Toss): Body => yard.toss(t),
    remove(body: Body) { yard.remove(body); },
    /** Moves everything on by `dt` seconds, however often the screen draws. */
    step(dt: number) { yard.step(dt); },
  };
}
export type Yard = ReturnType<typeof createYard>;
