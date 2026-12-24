// Addresses of the 3D files in public/models (KEV-570). Browsers keep these for a year (public/_headers), so each address
// carries a version made from the file's contents: change the file and everyone gets the new one. Always go through here.
// The list comes from astro.config.mjs. On the dev server it is read once at startup, but nothing is kept there.
declare const __MODEL_VERSIONS__: Record<string, string>;

const versions = __MODEL_VERSIONS__;

/** `path` as in '/models/objects/drone.glb'. */
export const modelFile = (path: string) => (versions[path] ? `${path}?v=${versions[path]}` : path);
