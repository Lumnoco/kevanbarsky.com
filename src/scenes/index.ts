import type { SceneFactory } from './types';

// Registry of hero scenes, loaded on demand so three.js never blocks the text.
export const scenes: Record<string, () => Promise<{ default: SceneFactory }>> = {
  bike: () => import('./bike'),
  kit: () => import('./kit'),
  pile: () => import('./pile'),
};
