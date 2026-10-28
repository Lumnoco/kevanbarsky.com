import type { Scene } from 'three';

export type Vec3 = [number, number, number];

/** A camera stop. The home page has one story chapter per pose, in order. */
export interface Pose {
  pos: Vec3;
  target: Vec3;
}

export interface SceneOptions {
  mobile: boolean;
  reducedMotion: boolean;
}

export interface FrameState {
  time: number;
  delta: number;
  /** Scroll progress through the story, 0..1 */
  progress: number;
  /** Index of the pose we're leaving */
  chapter: number;
  /** 0..1 eased blend toward the next pose */
  blend: number;
  /** Pointer position, -1..1 on each axis (0,0 on touch or reduced motion) */
  pointer: { x: number; y: number };
  /** Drag-to-spin from the visitor: extra yaw in radians, and its speed in radians/second */
  spin: { angle: number; velocity: number };
}

/**
 * A hero scene. Scenes are swappable: add a file next to kit.ts that default-exports a
 * factory, register it in index.ts, and set `heroScene` in src/data/site.ts.
 */
export interface HeroScene {
  scene: Scene;
  poses: Pose[];
  /** Whether the runtime should cast shadows (desktop only). */
  shadows?: boolean;
  /** Ambient-occlusion strength (0..1) the scene sets each frame; desktop only. */
  ao?: { strength: number };
  update(state: FrameState): void;
  dispose(): void;
}

export type SceneFactory = (opts: SceneOptions) => HeroScene;
