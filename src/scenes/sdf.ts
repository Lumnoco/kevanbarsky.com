// Molded surfaces from signed distance fields: simple shapes blended with a soft minimum, then
// meshed with marching cubes. Used where carbon tubes flow into each other at the frame's joints.
import * as THREE from 'three';
import { edgeTable, triTable } from 'three/addons/objects/MarchingCubes.js';

/** Distance from a point to a shape (negative inside), plus a box outside of which it can be skipped. */
export interface Prim {
  d: (x: number, y: number, z: number) => number;
  box: THREE.Box3;
}

const boxOf = (pts: THREE.Vector3[], pad: number) => new THREE.Box3().setFromPoints(pts).expandByScalar(pad);

/** A tapered capsule from a (radius ra) to b (radius rb). `aspect` is width (z) ÷ height, as in sweep(). */
export function roundCone(a: THREE.Vector3, b: THREE.Vector3, ra: number, rb: number, aspect = 1): Prim {
  // Squash z so the round section becomes the ellipse sweep() would make.
  const s = 1 / aspect;
  const q = 1 / Math.sqrt(aspect);
  const ax = a.x, ay = a.y, az = a.z * s;
  const bx = b.x - ax, by = b.y - ay, bz = b.z * s - az;
  const r1 = ra * q, r2 = rb * q;
  const l2 = bx * bx + by * by + bz * bz;
  const rr = r1 - r2;
  const a2 = l2 - rr * rr;
  const il2 = 1 / l2;
  const sr = Math.sign(rr) * rr * rr;
  return {
    box: boxOf([a, b], Math.max(ra, rb) * Math.max(q, 1 / q)),
    d: (x, y, z) => {
      const px = x - ax, py = y - ay, pz = z * s - az;
      const t = px * bx + py * by + pz * bz;
      const u = t - l2;
      const cx = px * l2 - bx * t, cy = py * l2 - by * t, cz = pz * l2 - bz * t;
      const x2 = cx * cx + cy * cy + cz * cz;
      const k = sr * x2;
      if (Math.sign(u) * a2 * u * u * l2 > k) return Math.sqrt(x2 + u * u * l2) * il2 - r2;
      if (Math.sign(t) * a2 * t * t * l2 < k) return Math.sqrt(x2 + t * t * l2) * il2 - r1;
      return (Math.sqrt(x2 * a2 * il2) + t * rr) * il2 - r1;
    },
  };
}

/** A cone with flat ends from a (radius ra) to b (radius rb). */
export function cappedCone(a: THREE.Vector3, b: THREE.Vector3, ra: number, rb: number): Prim {
  const bx = b.x - a.x, by = b.y - a.y, bz = b.z - a.z;
  const baba = bx * bx + by * by + bz * bz;
  const rba = rb - ra;
  const kk = rba * rba + baba;
  return {
    box: boxOf([a, b], Math.max(ra, rb)),
    d: (x, y, z) => {
      const px = x - a.x, py = y - a.y, pz = z - a.z;
      const paba = (px * bx + py * by + pz * bz) / baba;
      const r = Math.sqrt(Math.max(px * px + py * py + pz * pz - paba * paba * baba, 0));
      const cax = Math.max(0, r - (paba < 0.5 ? ra : rb));
      const cay = Math.abs(paba - 0.5) - 0.5;
      const f = Math.min(Math.max((rba * (r - ra) + paba * baba) / kk, 0), 1);
      const cbx = r - ra - f * rba;
      const cby = paba - f;
      const sign = cbx < 0 && cay < 0 ? -1 : 1;
      return sign * Math.sqrt(Math.min(cax * cax + cay * cay * baba, cbx * cbx + cby * cby * baba));
    },
  };
}

/** A cylinder along z, centred on c. */
export function cylinderZ(c: THREE.Vector3, r: number, halfLength: number): Prim {
  return {
    box: new THREE.Box3(new THREE.Vector3(c.x - r, c.y - r, c.z - halfLength), new THREE.Vector3(c.x + r, c.y + r, c.z + halfLength)),
    d: (x, y, z) => {
      const dx = Math.hypot(x - c.x, y - c.y) - r;
      const dz = Math.abs(z - c.z) - halfLength;
      return Math.min(Math.max(dx, dz), 0) + Math.hypot(Math.max(dx, 0), Math.max(dz, 0));
    },
  };
}

/** An ellipsoid with radii (rx, ry, rz), turned by `angle` about z. Approximate distance. */
export function ellipsoid(c: THREE.Vector3, rx: number, ry: number, rz: number, angle = 0): Prim {
  const cs = Math.cos(angle), sn = Math.sin(angle);
  const big = Math.max(rx, ry, rz);
  return {
    box: new THREE.Box3().setFromCenterAndSize(c, new THREE.Vector3(2 * big, 2 * big, 2 * rz)),
    d: (x, y, z) => {
      const dx = x - c.x, dy = y - c.y;
      const lx = (dx * cs + dy * sn) / rx, ly = (dy * cs - dx * sn) / ry, lz = (z - c.z) / rz;
      const k0 = Math.sqrt(lx * lx + ly * ly + lz * lz);
      const k1 = Math.sqrt((lx / rx) ** 2 + (ly / ry) ** 2 + (lz / rz) ** 2);
      return k1 > 0 ? (k0 * (k0 - 1)) / k1 : -Math.min(rx, ry, rz);
    },
  };
}

/** Keeps only the part of a shape on the side of the plane (point, normal) that the normal points away from. */
export function cut(p: Prim, point: THREE.Vector3, normal: THREE.Vector3): Prim {
  const { x: nx, y: ny, z: nz } = normal;
  const k = -point.dot(normal);
  return { box: p.box, d: (x, y, z) => Math.max(p.d(x, y, z), x * nx + y * ny + z * nz + k) };
}

// Marching-cubes corner offsets and the corners each of the 12 edges joins.
const CORNERS = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]];
const EDGES = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]];

/**
 * Meshes the surface of the shapes joined by a soft minimum (blend radius about k), sampled every
 * h metres. Only cells near the surface are visited: an octree descent skips space the distance
 * field proves empty.
 */
export function polygonize(prims: Prim[], h: number, k: number) {
  const pad = 0.1;
  const bounds = new THREE.Box3();
  prims.forEach((p) => bounds.union(p.box));
  bounds.expandByScalar(h * 2);
  const boxes = prims.map((p) => p.box.clone().expandByScalar(pad));
  const far = pad - k * Math.log(prims.length);
  const ds = new Float64Array(prims.length);
  const near: number[] = [];

  // Soft minimum: min − k·ln Σ exp(−(dᵢ − min)/k). Order-free, and shapes far away add nothing.
  const field = (x: number, y: number, z: number) => {
    near.length = 0;
    let m = Infinity;
    for (let i = 0; i < prims.length; i++) {
      const b = boxes[i];
      if (x < b.min.x || x > b.max.x || y < b.min.y || y > b.max.y || z < b.min.z || z > b.max.z) continue;
      const d = prims[i].d(x, y, z);
      ds[near.length] = d;
      near.push(i);
      if (d < m) m = d;
    }
    if (!near.length) return far;
    let s = 0;
    for (let i = 0; i < near.length; i++) s += Math.exp((m - ds[i]) / k);
    return m - k * Math.log(s);
  };

  const ox = bounds.min.x, oy = bounds.min.y, oz = bounds.min.z;
  const size = bounds.getSize(new THREE.Vector3());
  const top = 16;
  const nx = Math.ceil(size.x / h / top) * top, ny = Math.ceil(size.y / h / top) * top, nz = Math.ceil(size.z / h / top) * top;
  const sx = nx + 1, sxy = (nx + 1) * (ny + 1);
  const values = new Map<number, number>();
  const value = (i: number, j: number, l: number) => {
    const key = i + sx * j + sxy * l;
    let v = values.get(key);
    if (v === undefined) {
      v = field(ox + i * h, oy + j * h, oz + l * h);
      values.set(key, v);
    }
    return v;
  };

  const pos: number[] = [];
  const idx: number[] = [];
  const verts = new Map<number, number>();
  const corner = new Float64Array(8);
  const cellVerts = new Int32Array(12);

  const cell = (i: number, j: number, l: number) => {
    let cube = 0;
    for (let c = 0; c < 8; c++) {
      const [di, dj, dl] = CORNERS[c];
      corner[c] = value(i + di, j + dj, l + dl);
      if (corner[c] > 0) cube |= 1 << c;
    }
    const bits = edgeTable[cube];
    if (!bits) return;
    for (let e = 0; e < 12; e++) {
      if (!(bits & (1 << e))) continue;
      const [c0, c1] = EDGES[e];
      const A = CORNERS[c0], B = CORNERS[c1];
      const axis = A[0] !== B[0] ? 0 : A[1] !== B[1] ? 1 : 2;
      const lo = A[axis] < B[axis] ? A : B;
      const key = ((i + lo[0]) + sx * (j + lo[1]) + sxy * (l + lo[2])) * 3 + axis;
      let vi = verts.get(key);
      if (vi === undefined) {
        const t = corner[c0] / (corner[c0] - corner[c1]);
        vi = pos.length / 3;
        pos.push(ox + (i + A[0] + (B[0] - A[0]) * t) * h, oy + (j + A[1] + (B[1] - A[1]) * t) * h, oz + (l + A[2] + (B[2] - A[2]) * t) * h);
        verts.set(key, vi);
      }
      cellVerts[e] = vi;
    }
    for (let t = cube * 16; triTable[t] !== -1; t += 3) idx.push(cellVerts[triTable[t]], cellVerts[triTable[t + 1]], cellVerts[triTable[t + 2]]);
  };

  // Octree descent: a block whose centre is further from the surface than its half-diagonal is empty.
  const descend = (i: number, j: number, l: number, n: number) => {
    const half = n / 2;
    const d = field(ox + (i + half) * h, oy + (j + half) * h, oz + (l + half) * h);
    if (Math.abs(d) > n * h * 0.87 * 1.2) return;
    if (n === 1) return cell(i, j, l);
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) for (let c = 0; c < 2; c++) descend(i + a * half, j + b * half, l + c * half, half);
  };
  for (let i = 0; i < nx; i += top) for (let j = 0; j < ny; j += top) for (let l = 0; l < nz; l += top) descend(i, j, l, top);

  // Smooth normals from the field's gradient.
  const nor = new Float32Array(pos.length);
  const e = h * 0.5;
  for (let v = 0; v < pos.length; v += 3) {
    const [x, y, z] = [pos[v], pos[v + 1], pos[v + 2]];
    const g = new THREE.Vector3(field(x + e, y, z) - field(x - e, y, z), field(x, y + e, z) - field(x, y - e, z), field(x, y, z + e) - field(x, y, z - e)).normalize();
    nor[v] = g.x;
    nor[v + 1] = g.y;
    nor[v + 2] = g.z;
  }
  // Face the triangles outward (the table's winding depends on its inside/outside convention).
  if (idx.length) {
    const [a, b, c] = [idx[0], idx[1], idx[2]].map((n) => new THREE.Vector3(pos[n * 3], pos[n * 3 + 1], pos[n * 3 + 2]));
    const face = b.sub(a).cross(c.sub(a));
    if (face.dot(new THREE.Vector3(nor[idx[0] * 3], nor[idx[0] * 3 + 1], nor[idx[0] * 3 + 2])) < 0) {
      for (let t = 0; t < idx.length; t += 3) [idx[t + 1], idx[t + 2]] = [idx[t + 2], idx[t + 1]];
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  geo.setIndex(idx);
  return geo;
}
