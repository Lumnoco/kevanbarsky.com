import * as THREE from 'three';

const clamp = THREE.MathUtils.clamp;

/** One contact per paw. Keep the anchor in world coordinates, never on a moving bone. */
export class Contact {
  private anchor = new THREE.Vector3();
  private error = new THREE.Vector3();
  private planted = false;
  private slack = new THREE.Vector3();
  private slackFrom = 0;

  place(root: THREE.Group, target: THREE.Vector3, stance: boolean, swing: number, strength: number, belt: number, dt = 0) {
    if (strength <= 0) {
      this.planted = false;
      this.error.setScalar(0);
      this.slack.setScalar(0);
      return;
    }
    if (stance) {
      if (!this.planted) this.anchor.copy(target).applyMatrix4(root.matrixWorld);
      else if (belt) this.anchor.addScaledVector(new THREE.Vector3().setFromMatrixColumn(root.matrixWorld, 0), -belt);
      this.error.copy(this.anchor);
      root.worldToLocal(this.error);
      this.error.sub(target);
      // A catch jump or finale pitch belongs to the root, not to the feet.
      this.error.y = 0;
      // When the game teleports her or changes direction abruptly, don't stretch a leg across the yard.
      // The real Zoë (she passes dt) takes a quick little step instead, well before the leg is stretched straight.
      if (this.error.lengthSq() > (dt ? 0.12 : 0.22) ** 2) {
        if (dt && this.error.lengthSq() < 0.5 ** 2) { this.slack.add(this.error); this.slackFrom = this.slack.length(); }
        this.anchor.copy(target).applyMatrix4(root.matrixWorld);
        this.error.setScalar(0);
      }
    }
    this.planted = stance;
    // Release the final stance correction gradually, not in a single frame at toe-off.
    target.addScaledVector(this.error, strength * (1 - THREE.MathUtils.smoothstep(swing, 0, 0.55)));
    const left = this.slack.length();
    if (left > 1e-4) {
      target.addScaledVector(this.slack, strength);
      const k = Math.min(1, left / this.slackFrom);
      target.y += strength * this.slackFrom * 1.2 * k * k * (1 - k); // the paw leaves the ground for it
      this.slack.multiplyScalar(Math.exp(-dt * 13));
    }
  }
}

// Analytic critically damped spring: stable even on a slow frame.
class Spring {
  value = 0;
  velocity = 0;
  step(target: number, rate: number, dt: number) {
    const delta = this.value - target, c = this.velocity + rate * delta;
    const decay = Math.exp(-rate * dt);
    this.velocity = (this.velocity - c * rate * dt) * decay;
    return this.value = target + (delta + c * dt) * decay;
  }
}

export function secondaryMotion() {
  const ears = [new Spring(), new Spring()];
  const trail = [new Spring(), new Spring(), new Spring()];
  const gaze = new Spring();
  return (dt: number, neck: THREE.Bone, head: THREE.Bone, flaps: THREE.Bone[], tail: THREE.Bone[],
    moving: number, run: number, turn: number, accel: number, bob: number, pitch: number, flex: number, weight: number) => {
    const lead = clamp(turn * 0.06, -0.21, 0.21) * moving;
    const stabilize = gaze.step(-0.42 * pitch + 0.35 * flex - 0.07 * run - 0.035 * accel, 26, dt);
    neck.rotation.set(0, lead * weight, stabilize * weight);
    head.rotation.z -= stabilize * weight * 0.76;
    head.rotation.y -= lead * weight * 0.35;
    flaps.forEach((ear, i) => {
      const side = i ? 1 : -1;
      const lag = ears[i].step(bob * 5 + 0.45 * pitch + side * lead * 0.35, 23 + 2 * i, dt);
      ear.rotation.set(side * weight * (lag + 0.12 * run), 0, weight * (lag - 0.32 * run - 0.09 * accel));
    });
    tail.forEach((bone, i) => {
      const follow = trail[i].step(-0.45 * lead - 0.08 * accel + 0.22 * flex, 21 - 4 * i, dt);
      bone.rotation.z += weight * follow;
    });
  };
}

/**
 * A soft tail of any number of joints: each follows the one before it, a little later and a little looser, so swings run
 * down to the tip, and it lags behind when her rump bounces or turns. Returns each joint's [sideways, up and down] turn.
 */
export function softTail(joints: number) {
  const side = Array.from({ length: joints }, () => new Spring()), rise = Array.from({ length: joints }, () => new Spring());
  let height = NaN, heading = 0;
  return (dt: number, wag: (lag: number) => number, rumpHeight: number, rumpHeading: number, turn: number, weight: number): [number, number][] => {
    const up = Number.isNaN(height) ? 0 : clamp((rumpHeight - height) / Math.max(dt, 1e-3), -1.2, 1.2);
    const round = Number.isNaN(height) ? 0 : clamp((rumpHeading - heading) / Math.max(dt, 1e-3) + turn, -3, 3);
    height = rumpHeight;
    heading = rumpHeading;
    return side.map((s, i) => {
      const u = i / Math.max(1, joints - 1), rate = 20 - 11 * u; // the tip is loosest
      const y = s.step(wag(u) * (0.7 + 0.75 * u) - round * (0.02 + 0.05 * u), rate, dt), z = rise[i].step(up * (0.08 + 0.3 * u), rate, dt);
      return [y * weight, z * weight];
    });
  };
}
