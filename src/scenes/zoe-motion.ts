import * as THREE from 'three';

const clamp = THREE.MathUtils.clamp;

/** One contact per paw. Keep the anchor in world coordinates, never on a moving bone. */
export class Contact {
  private anchor = new THREE.Vector3();
  private error = new THREE.Vector3();
  private planted = false;

  place(root: THREE.Group, target: THREE.Vector3, stance: boolean, swing: number, strength: number, belt: number) {
    if (strength <= 0) {
      this.planted = false;
      this.error.setScalar(0);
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
      if (this.error.lengthSq() > 0.22 ** 2) {
        this.anchor.copy(target).applyMatrix4(root.matrixWorld);
        this.error.setScalar(0);
      }
    }
    this.planted = stance;
    // Release the final stance correction gradually, not in a single frame at toe-off.
    target.addScaledVector(this.error, strength * (1 - THREE.MathUtils.smoothstep(swing, 0, 0.55)));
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
