// The throwing in Zoë's yard (KEV-430), kept apart from fetch.ts so Rapier downloads after she is on screen (KEV-562).
import RAPIER from '@dimforge/rapier3d';
import { slices } from './pace';

export const GRAVITY = 14;
type XYZ = { x: number; y: number; z: number };
export type Body = RAPIER.RigidBody;
export interface Toss { at: XYZ; turn: XYZ & { w: number }; velocity: XYZ; spin: XYZ; half: XYZ; airDrag: number; spinDrag: number; bounce: number }

export function createYard() {
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  const fence = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  let walls: RAPIER.Collider[] = [];
  return {
    /** The ground, and a fence just outside the view. */
    build(halfW: number, back: number, front: number) {
      for (const c of walls) world.removeCollider(c, false);
      const add = (hx: number, hy: number, hz: number, x: number, y: number, z: number) =>
        world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setFriction(0.9).setRestitution(0.2), fence);
      walls = [add(40, 1, 40, 0, -1, 0), add(1, 20, 40, -halfW - 1, 0, 0), add(1, 20, 40, halfW + 1, 0, 0), add(40, 20, 1, 0, 0, back - 1), add(40, 20, 1, 0, 0, front + 1)];
    },
    toss(t: Toss): Body {
      const body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(t.at.x, t.at.y, t.at.z).setRotation(t.turn).setLinvel(t.velocity.x, t.velocity.y, t.velocity.z).setAngvel(t.spin)
        .setLinearDamping(t.airDrag).setAngularDamping(t.spinDrag).setCcdEnabled(true));
      world.createCollider(RAPIER.ColliderDesc.cuboid(t.half.x, t.half.y, t.half.z).setFriction(0.8).setRestitution(t.bounce).setDensity(1), body);
      return body;
    },
    remove(body: Body) { world.removeRigidBody(body); },
    /** Moves everything on by `dt` seconds, however often the screen draws. */
    step(dt: number) {
      const { count, each } = slices(dt);
      world.timestep = each;
      for (let i = 0; i < count; i++) world.step();
    },
    free() { world.free(); },
  };
}
export type Yard = ReturnType<typeof createYard>;
