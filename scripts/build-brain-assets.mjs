import fs from "node:fs";
import path from "node:path";

/**
 * DATRONIX '27 — Clean-Room Procedural Neural Brain Generator (PEND-010 Resolution)
 *
 * Generates an original mathematical bilateral neural brain manifold, synthetic
 * domain-warped gyral/sulcal folding scalar field, curved gyral optical filaments,
 * cerebellar folia contours, deep interior thalamocortical tracts, volumetric
 * data particles, synaptic hubs, braided 14x3 external data ribbons, and a
 * watertight depth-only occluder shell.
 *
 * Zero external anatomical datasets, FreeSurfer files, or restricted surfaces are read.
 * Reproducible via documented deterministic PRNG seed: 27022027.
 */

const OUT_DIR = path.resolve("public/assets/brain");
const PROCEDURAL_SEED = 27022027;

function createPrng(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function seeded(seed) {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0 || 1), 0, 1);
  return t * t * (3 - 2 * t);
}

function buildIcosphere(subdivisions) {
  const phi = (1 + Math.sqrt(5)) / 2;
  const baseVerts = [
    [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
    [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
    [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1],
  ].map(([x, y, z]) => {
    const l = Math.hypot(x, y, z) || 1;
    return [x / l, y / l, z / l];
  });

  let faces = [
    0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11,
    1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
    3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9,
    4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1,
  ];
  const verts = [...baseVerts];

  for (let s = 0; s < subdivisions; s++) {
    const midpointCache = new Map();
    const nextFaces = [];

    const getMid = (i1, i2) => {
      const key = i1 < i2 ? `${i1}_${i2}` : `${i2}_${i1}`;
      const hit = midpointCache.get(key);
      if (hit !== undefined) return hit;
      const a = verts[i1];
      const b = verts[i2];
      const mx = (a[0] + b[0]) * 0.5;
      const my = (a[1] + b[1]) * 0.5;
      const mz = (a[2] + b[2]) * 0.5;
      const l = Math.hypot(mx, my, mz) || 1;
      const idx = verts.length;
      verts.push([mx / l, my / l, mz / l]);
      midpointCache.set(key, idx);
      return idx;
    };

    for (let i = 0; i < faces.length; i += 3) {
      const v0 = faces[i];
      const v1 = faces[i + 1];
      const v2 = faces[i + 2];
      const a = getMid(v0, v1);
      const b = getMid(v1, v2);
      const c = getMid(v2, v0);
      nextFaces.push(v0, a, c, v1, b, a, v2, c, b, a, b, c);
    }
    faces = nextFaces;
  }

  return { verts, faces };
}

/**
 * Multi-scale domain-warped cortical gyri & sulci folding scalar field.
 * Produces meandering serpentine ridges across all lobes.
 */
function evaluateGyralField(x, y, z, side) {
  const hemiShift = side > 0 ? 0.53 : -0.61;
  // Gentle multi-scale coordinate domain warp for long, flowing cortical gyral folds (no high-freq zigzags)
  const qx = x + 0.14 * Math.sin(y * 3.4 + z * 2.8 + hemiShift);
  const qy = y + 0.14 * Math.cos(z * 3.2 - x * 3.0 - hemiShift);
  const qz = z + 0.14 * Math.sin(x * 3.1 + y * 3.3 + hemiShift * 0.7);

  const w1 = Math.sin(qx * 5.1 + qz * 2.9 + 1.35 * Math.sin(qy * 3.4 + qz * 2.7));
  const w2 = Math.cos(qy * 5.4 - qx * 3.0 + 1.25 * Math.cos(qz * 3.5 - qx * 2.6));

  const ridge1 = 1.0 - Math.abs(w1 * 0.62 + w2 * 0.38);
  const ridge2 = 1.0 - Math.abs(w2 * 0.55 - w1 * 0.45);
  return clamp(Math.pow(ridge1 * 0.58 + ridge2 * 0.42, 0.76), 0, 1);
}

/**
 * Pure mathematical sculpt of a single cerebral hemisphere (Y-up, +Z anterior/frontal, +X right).
 * Elongated human brain proportions (~1.66 A-P length vs 0.78 height), arched frontal/parietal silhouette,
 * full temporal lobe under Sylvian fissure, and sub-occipital recess cradling the cerebellum.
 */
function sculptCerebralPoint(sx, sy, sz, side) {
  let x = sx * 0.72;
  let y = sy * 0.78;
  let z = sz * 1.66;

  // Flatten medial wall cleanly against the longitudinal interhemispheric fissure
  const medial = side > 0 ? -sx : sx;
  if (medial > 0) {
    const flatWeight = smoothstep(0.0, 0.85, medial);
    x *= 1.0 - 0.84 * flatWeight;
  }
  const fissureGap = 0.044 + 0.024 * (1.0 - smoothstep(-0.2, 0.75, sy));
  x += side * fissureGap;

  // Smooth rounded frontal pole curving gently down into orbital base
  const frontalT = smoothstep(0.20, 1.0, sz);
  x *= 1.0 - 0.10 * frontalT;
  y -= 0.06 * frontalT * frontalT;
  if (sz > 0.12 && sy < -0.22) {
    const orb = smoothstep(-0.22, -0.92, sy) * smoothstep(0.12, 0.90, sz);
    y += 0.14 * orb;
  }

  // Smooth central-parietal dorsal arch
  const parietalArch = smoothstep(0.0, 0.95, sy) * Math.exp(-Math.pow((sz + 0.06) / 0.88, 2));
  y += 0.055 * parietalArch;
  x *= 1.0 + 0.06 * parietalArch;

  // Rounded occipital lobe tucked cleanly above the cerebellar notch
  const occT = smoothstep(-0.25, -1.0, sz);
  x *= 1.0 - 0.16 * occT;
  y += 0.05 * occT;
  if (sz < -0.18 && sy < -0.04) {
    const fossa = smoothstep(-0.18, -0.95, sz) * smoothstep(-0.04, -0.92, sy);
    y += 0.34 * fossa;
  }

  // Prominent lateral temporal lobe extending below the Sylvian fissure
  const lateralMask = smoothstep(0.12, 0.76, Math.abs(sx));
  const temporalZ = Math.exp(-Math.pow((sz - 0.02) / 0.56, 2));
  const temporalY = smoothstep(0.08, -0.70, sy);
  const temporalLobe = lateralMask * temporalZ * temporalY;
  x += side * 0.22 * temporalLobe;
  y -= 0.25 * temporalLobe;
  z += 0.18 * temporalLobe;

  // Sylvian fissure cleft curving upward & backward
  const sylvianY = -0.09 + 0.24 * (1.0 - clamp((sz + 0.38) / 0.95, 0, 1));
  const sylvianGroove =
    lateralMask *
    Math.exp(-Math.pow((sy - sylvianY) / 0.095, 2)) *
    smoothstep(-0.44, 0.50, sz) *
    smoothstep(0.65, 0.02, sz);
  x -= side * 0.08 * sylvianGroove;

  // Gyral folding displacement
  const gyrus = evaluateGyralField(x, y, z, side);
  const ridgeDisp = (gyrus - 0.48) * 0.052;
  const rLen = Math.hypot(x - side * 0.4, y, z) || 1;
  x += ((x - side * 0.4) / rLen) * ridgeDisp;
  y += (y / rLen) * ridgeDisp;
  z += (z / rLen) * ridgeDisp;

  const sulc = clamp(gyrus - sylvianGroove * 0.45, 0, 1);
  return { pos: [x, y, z], sulc };
}

/**
 * Pure mathematical cerebellum sculpt tucked symmetrically under the posterior occipital shelf.
 */
function sculptCerebellarPoint(sx, sy, sz, side) {
  let x = sx * 0.42 + side * 0.31;
  let y = sy * 0.31 - 0.54;
  let z = sz * 0.44 - 0.78;

  if (sy > 0.15) {
    y -= 0.05 * (sy - 0.15);
  }
  const folia = 0.5 + 0.5 * Math.sin(y * 38.0 + z * 9.0);
  x += side * (folia - 0.5) * 0.015;
  y += (folia - 0.5) * 0.012;
  return { pos: [x, y, z], sulc: clamp(0.32 + folia * 0.68, 0, 1) };
}

function buildHemisphereSurface(hemiMesh, cerebMesh, side) {
  const hemiVerts = hemiMesh.verts.length;
  const cerebVerts = cerebMesh.verts.length;
  const totalV = hemiVerts + cerebVerts;

  const positions = new Float32Array(totalV * 3);
  const sulc = new Float32Array(totalV);

  for (let i = 0; i < hemiVerts; i++) {
    const [sx, sy, sz] = hemiMesh.verts[i];
    const res = sculptCerebralPoint(sx, sy, sz, side);
    positions[i * 3] = res.pos[0];
    positions[i * 3 + 1] = res.pos[1];
    positions[i * 3 + 2] = res.pos[2];
    sulc[i] = res.sulc;
  }

  for (let i = 0; i < cerebVerts; i++) {
    const [sx, sy, sz] = cerebMesh.verts[i];
    const res = sculptCerebellarPoint(sx, sy, sz, side);
    const dst = hemiVerts + i;
    positions[dst * 3] = res.pos[0];
    positions[dst * 3 + 1] = res.pos[1];
    positions[dst * 3 + 2] = res.pos[2];
    sulc[dst] = res.sulc;
  }

  const faces = new Int32Array(hemiMesh.faces.length + cerebMesh.faces.length);
  faces.set(hemiMesh.faces, 0);
  for (let i = 0; i < cerebMesh.faces.length; i++) {
    faces[hemiMesh.faces.length + i] = cerebMesh.faces[i] + hemiVerts;
  }

  return {
    positions,
    sulc,
    faces,
    hemiFaces: new Int32Array(hemiMesh.faces),
    cerebFaces: new Int32Array(cerebMesh.faces),
    vertexCount: totalV,
    cerebralVertexCount: hemiVerts,
    cerebellarVertexCount: cerebVerts,
  };
}

function computeNormals(coords, faces, vertexCount) {
  const normals = new Float32Array(vertexCount * 3);
  for (let i = 0; i < faces.length; i += 3) {
    const a = faces[i] * 3;
    const b = faces[i + 1] * 3;
    const c = faces[i + 2] * 3;

    const ax = coords[a], ay = coords[a + 1], az = coords[a + 2];
    const bx = coords[b], by = coords[b + 1], bz = coords[b + 2];
    const cx = coords[c], cy = coords[c + 1], cz = coords[c + 2];

    const abx = bx - ax, aby = by - ay, abz = bz - az;
    const acx = cx - ax, acy = cy - ay, acz = cz - az;

    const nx = aby * acz - abz * acy;
    const ny = abz * acx - abx * acz;
    const nz = abx * acy - aby * acx;

    normals[a] += nx; normals[a + 1] += ny; normals[a + 2] += nz;
    normals[b] += nx; normals[b + 1] += ny; normals[b + 2] += nz;
    normals[c] += nx; normals[c + 1] += ny; normals[c + 2] += nz;
  }

  for (let i = 0; i < vertexCount; i++) {
    const idx = i * 3;
    const len = Math.hypot(normals[idx], normals[idx + 1], normals[idx + 2]) || 1;
    normals[idx] /= len;
    normals[idx + 1] /= len;
    normals[idx + 2] /= len;
  }
  return normals;
}

function buildAdjacency(faces, vertexCount, vertexOffset = 0) {
  const adj = Array.from({ length: vertexCount }, () => []);
  for (let i = 0; i < faces.length; i += 3) {
    const v0 = faces[i] - vertexOffset;
    const v1 = faces[i + 1] - vertexOffset;
    const v2 = faces[i + 2] - vertexOffset;
    if (v0 >= 0 && v1 >= 0 && v2 >= 0 && v0 < vertexCount && v1 < vertexCount && v2 < vertexCount) {
      if (!adj[v0].includes(v1)) adj[v0].push(v1);
      if (!adj[v0].includes(v2)) adj[v0].push(v2);
      if (!adj[v1].includes(v0)) adj[v1].push(v0);
      if (!adj[v1].includes(v2)) adj[v1].push(v2);
      if (!adj[v2].includes(v0)) adj[v2].push(v0);
      if (!adj[v2].includes(v1)) adj[v2].push(v1);
    }
  }
  return adj;
}

function catmullRomPoint(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return [
    0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
    0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
    0.5 * ((2 * p1[2]) + (-p0[2] + p2[2]) * t + (2 * p0[2] - 5 * p1[2] + 4 * p2[2] - p3[2]) * t2 + (-p0[2] + 3 * p1[2] - 3 * p2[2] + p3[2]) * t3),
  ];
}

function sampleCatmullRomChain(controlPoints, samplesPerSpan) {
  if (controlPoints.length < 2) return [];
  const pts = [controlPoints[0], ...controlPoints, controlPoints[controlPoints.length - 1]];
  const sampled = [];
  for (let i = 1; i < pts.length - 2; i++) {
    const p0 = pts[i - 1], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2];
    const steps = i === pts.length - 3 ? samplesPerSpan + 1 : samplesPerSpan;
    for (let s = 0; s < steps; s++) {
      const t = s / samplesPerSpan;
      sampled.push(catmullRomPoint(p0, p1, p2, p3, t));
    }
  }
  return sampled;
}

// Build Left & Right hemispheres (each: 10,242 cerebral + 642 cerebellar = 21,768 total vertices)
const cerebralGeo = buildIcosphere(5);
const cerebellarGeo = buildIcosphere(3);

const left = buildHemisphereSurface(cerebralGeo, cerebellarGeo, -1);
const right = buildHemisphereSurface(cerebralGeo, cerebellarGeo, 1);

const totalVerts = left.vertexCount + right.vertexCount;
const rawPositions = new Float32Array(totalVerts * 3);
const rawSulc = new Float32Array(totalVerts);

rawPositions.set(left.positions, 0);
rawPositions.set(right.positions, left.vertexCount * 3);
rawSulc.set(left.sulc, 0);
rawSulc.set(right.sulc, left.vertexCount);

// Normalize extent to 4.2 units (boundingRadius ~2.1) centered at origin
let minX = Infinity, maxX = -Infinity;
let minY = Infinity, maxY = -Infinity;
let minZ = Infinity, maxZ = -Infinity;
for (let i = 0; i < totalVerts; i++) {
  const idx = i * 3;
  minX = Math.min(minX, rawPositions[idx]);
  maxX = Math.max(maxX, rawPositions[idx]);
  minY = Math.min(minY, rawPositions[idx + 1]);
  maxY = Math.max(maxY, rawPositions[idx + 1]);
  minZ = Math.min(minZ, rawPositions[idx + 2]);
  maxZ = Math.max(maxZ, rawPositions[idx + 2]);
}

const cx = (minX + maxX) / 2;
const cy = (minY + maxY) / 2;
const cz = (minZ + maxZ) / 2;
const maxExtent = Math.max(maxX - minX, maxY - minY, maxZ - minZ);
const normScale = 4.2 / maxExtent;

for (let i = 0; i < totalVerts; i++) {
  const idx = i * 3;
  rawPositions[idx] = (rawPositions[idx] - cx) * normScale;
  rawPositions[idx + 1] = (rawPositions[idx + 1] - cy) * normScale;
  rawPositions[idx + 2] = (rawPositions[idx + 2] - cz) * normScale;
}

const leftNormals = computeNormals(
  rawPositions.subarray(0, left.vertexCount * 3),
  left.faces,
  left.vertexCount,
);
const rightNormals = computeNormals(
  rawPositions.subarray(left.vertexCount * 3),
  right.faces,
  right.vertexCount,
);
const allNormals = new Float32Array(totalVerts * 3);
allNormals.set(leftNormals, 0);
allNormals.set(rightNormals, left.vertexCount * 3);

// Keep cerebral and cerebellar adjacency strictly separate so paths never bridge vertically off the cortex!
const adjLeftCereb = buildAdjacency(left.hemiFaces, left.cerebralVertexCount, 0);
const adjRightCereb = buildAdjacency(right.hemiFaces, right.cerebralVertexCount, 0);
const adjLeftCerebellum = buildAdjacency(left.cerebFaces, left.cerebellarVertexCount, 0);
const adjRightCerebellum = buildAdjacency(right.cerebFaces, right.cerebellarVertexCount, 0);

const prng = createPrng(PROCEDURAL_SEED);

const primaryPositions = [];
const primaryMeta = [];
const secondaryPositions = [];
const secondaryMeta = [];
const hubPositions = [];
const hubNormals = [];
const hubSeeds = [];
const hubSeen = new Set();

function pushSegment(posArr, metaArr, a, b, p0, p1, seed, isBridge) {
  posArr.push(
    Number(a[0].toFixed(4)), Number(a[1].toFixed(4)), Number(a[2].toFixed(4)),
    Number(b[0].toFixed(4)), Number(b[1].toFixed(4)), Number(b[2].toFixed(4)),
  );
  metaArr.push(
    Number(p0.toFixed(3)),
    Number(p1.toFixed(3)),
    Number(seed.toFixed(3)),
    isBridge,
  );
}

function getElevatedPoint(vertIdx, lift = 0.022) {
  const i3 = vertIdx * 3;
  return [
    rawPositions[i3] + allNormals[i3] * lift,
    rawPositions[i3 + 1] + allNormals[i3 + 1] * lift,
    rawPositions[i3 + 2] + allNormals[i3 + 2] * lift,
  ];
}

/**
 * Trace uniformly distributed, winding gyral pathways across the cortical mesh.
 * Combines mild forward momentum (0.42), gyral crest affinity (1.55), and oscillatory
 * curl steering so lines curve gracefully along cortical folds instead of straight chords.
 */
function traceSerpentineChain(adj, offset, seedOffset, chainCount, nodeHops, isPrimary, isRidge = false) {
  const vCount = adj.length;
  // Sort vertices spatially along Z + Y so stratified sampling guarantees balanced spread across ALL lobes
  const spatialOrder = Array.from({ length: vCount }, (_, idx) => idx).sort((ia, ib) => {
    const za = rawPositions[(offset + ia) * 3 + 2];
    const zb = rawPositions[(offset + ib) * 3 + 2];
    if (Math.abs(za - zb) > 0.08) return za - zb;
    return rawPositions[(offset + ia) * 3 + 1] - rawPositions[(offset + ib) * 3 + 1];
  });

  for (let c = 0; c < chainCount; c++) {
    const binIdx = Math.floor(((c + seeded(c * 29 + seedOffset)) / chainCount) * (vCount - 1));
    let curr = spatialOrder[clamp(binIdx, 0, vCount - 1)];
    for (let attempt = 0; attempt < 3; attempt++) {
      const neighbors = adj[curr];
      if (!neighbors || neighbors.length === 0) break;
      const cand = neighbors[Math.floor(seeded(c * 41 + attempt * 7 + seedOffset) * neighbors.length)];
      if (rawSulc[offset + cand] > rawSulc[offset + curr]) curr = cand;
    }

    const visited = new Set([curr]);
    // Lift cleanly above triangles so spline chord sag never dives inside the colorWrite:false occluder shell
    const lift = isRidge ? 0.068 : isPrimary ? 0.056 : 0.044;
    const chainPts = [getElevatedPoint(offset + curr, lift)];
    const startIdx = offset + curr;
    let dirX = 0, dirY = 0, dirZ = 0;
    const curlDir = c % 2 === 0 ? 1 : -1;

    for (let s = 0; s < nodeHops; s++) {
      const neighbors = adj[curr];
      if (!neighbors || neighbors.length === 0) break;

      let best = -1;
      let bestScore = -Infinity;
      const c3 = (offset + curr) * 3;
      const turnBias = Math.sin(s * 0.35 + c * 1.1) * 0.14 * curlDir;

      for (let n = 0; n < neighbors.length; n++) {
        const cand = neighbors[n];
        if (visited.has(cand) && neighbors.length > 2) continue;

        const n3 = (offset + cand) * 3;
        const dx = rawPositions[n3] - rawPositions[c3];
        const dy = rawPositions[n3 + 1] - rawPositions[c3 + 1];
        const dz = rawPositions[n3 + 2] - rawPositions[c3 + 2];
        const len = Math.hypot(dx, dy, dz) || 1;
        const ndx = dx / len, ndy = dy / len, ndz = dz / len;

        // Smooth organic gyral flow (0.76 forward momentum + gentle curve + gyral ridge bias)
        const momentum = s > 0 ? ndx * dirX + ndy * dirY + ndz * dirZ : 0;
        const crossTurn = s > 0 ? (ndy * dirZ - ndz * dirY) * turnBias : 0;
        const gyralAffinity = rawSulc[offset + cand] * (isRidge ? 1.55 : isPrimary ? 1.15 : 0.68);
        const jitter = seeded(c * 131 + s * 19 + n + seedOffset) * 0.22;
        const score = momentum * 0.76 + crossTurn + gyralAffinity + jitter;

        if (score > bestScore) {
          bestScore = score;
          best = cand;
        }
      }

      if (best === -1) break;
      const b3 = (offset + best) * 3;
      const dx = rawPositions[b3] - rawPositions[c3];
      const dy = rawPositions[b3 + 1] - rawPositions[c3 + 1];
      const dz = rawPositions[b3 + 2] - rawPositions[c3 + 2];
      const len = Math.hypot(dx, dy, dz) || 1;
      dirX = dx / len; dirY = dy / len; dirZ = dz / len;

      visited.add(best);
      curr = best;
      chainPts.push(getElevatedPoint(offset + curr, lift));
    }

    if (chainPts.length < 4) continue;

    const sampled = sampleCatmullRomChain(chainPts, isPrimary || isRidge ? 3 : 2);
    const seed = seeded(c * 43 + seedOffset + 11);
    const posTarget = isPrimary || isRidge ? primaryPositions : secondaryPositions;
    const metaTarget = isPrimary || isRidge ? primaryMeta : secondaryMeta;
    const kindFlag = isRidge ? 2 : 0;

    for (let k = 0; k < sampled.length - 1; k++) {
      pushSegment(
        posTarget,
        metaTarget,
        sampled[k],
        sampled[k + 1],
        k / (sampled.length - 1),
        (k + 1) / (sampled.length - 1),
        seed,
        kindFlag,
      );
    }

    if (isPrimary) {
      const endIdx = offset + curr;
      for (const hIdx of [startIdx, endIdx]) {
        if (!hubSeen.has(hIdx) && hubSeen.size < 480) {
          hubSeen.add(hIdx);
          const p = getElevatedPoint(hIdx, 0.064);
          const n3 = hIdx * 3;
          hubPositions.push(Number(p[0].toFixed(4)), Number(p[1].toFixed(4)), Number(p[2].toFixed(4)));
          hubNormals.push(Number(allNormals[n3].toFixed(3)), Number(allNormals[n3 + 1].toFixed(3)), Number(allNormals[n3 + 2].toFixed(3)));
          hubSeeds.push(Number(seeded(hIdx + 501).toFixed(3)));
        }
      }
    }
  }
}

// Primary cortical winding filaments (balanced 195 chains per cerebral hemisphere)
traceSerpentineChain(adjLeftCereb, 0, 120, 195, 13, true, false);
traceSerpentineChain(adjRightCereb, left.vertexCount, 4200, 195, 13, true, false);

// Secondary fine serpentine meshwork across cortex (340 short curved arcs per hemisphere)
traceSerpentineChain(adjLeftCereb, 0, 8100, 340, 7, false, false);
traceSerpentineChain(adjRightCereb, left.vertexCount, 12100, 340, 7, false, false);

// Gyral Crest Silhouette Trunks (54 prominent ridges per hemisphere, kind = 2)
traceSerpentineChain(adjLeftCereb, 0, 18100, 54, 14, true, true);
traceSerpentineChain(adjRightCereb, left.vertexCount, 22100, 54, 14, true, true);

// Dedicated Horizontal Folia Curves on Left & Right Cerebellum Lobes (zero downward drift)
traceSerpentineChain(adjLeftCerebellum, left.cerebralVertexCount, 26100, 26, 8, false, false);
traceSerpentineChain(adjRightCerebellum, left.vertexCount + right.cerebralVertexCount, 28100, 26, 8, false, false);

// Corpus Callosum Inter-Hemispheric Bridges (kind = 1)
const leftMedial = [];
const rightMedial = [];
for (let i = 0; i < left.cerebralVertexCount; i++) {
  const x = rawPositions[i * 3], y = rawPositions[i * 3 + 1];
  if (x > -0.45 && x < 0.05 && y > -0.35 && y < 0.65) leftMedial.push(i);
}
for (let i = 0; i < right.cerebralVertexCount; i++) {
  const idx = left.vertexCount + i;
  const x = rawPositions[idx * 3], y = rawPositions[idx * 3 + 1];
  if (x >= -0.05 && x < 0.45 && y > -0.35 && y < 0.65) rightMedial.push(idx);
}

for (let b = 0; b < 72; b++) {
  const li = leftMedial[Math.floor(prng() * leftMedial.length)];
  const lx = rawPositions[li * 3], ly = rawPositions[li * 3 + 1], lz = rawPositions[li * 3 + 2];
  let bestR = rightMedial[0], bestD = Infinity;
  for (let r = 0; r < rightMedial.length; r += 3) {
    const ri = rightMedial[r];
    const d = Math.hypot(rawPositions[ri * 3 + 1] - ly, rawPositions[ri * 3 + 2] - lz);
    if (d < bestD) { bestD = d; bestR = ri; }
  }
  const rx = rawPositions[bestR * 3], ry = rawPositions[bestR * 3 + 1], rz = rawPositions[bestR * 3 + 2];
  const mx = (lx + rx) / 2;
  const my = (ly + ry) / 2 + 0.16;
  const mz = (lz + rz) / 2;
  const sampled = sampleCatmullRomChain([[lx, ly, lz], [mx, my, mz], [rx, ry, rz]], 6);
  const seed = seeded(b * 41 + 777);
  for (let k = 0; k < sampled.length - 1; k++) {
    pushSegment(
      primaryPositions,
      primaryMeta,
      sampled[k],
      sampled[k + 1],
      k / (sampled.length - 1),
      (k + 1) / (sampled.length - 1),
      seed,
      1,
    );
  }
}

// Layer 2 — Deep Internal Volumetric Core (5,200 volumetric data nodes + 210 curved internal optical tracts)
const interiorParticlePos = [];
const interiorParticleMeta = [];
const INTERIOR_PARTICLE_COUNT = 5200;
for (let i = 0; i < INTERIOR_PARTICLE_COUNT; i++) {
  const r1 = seeded(i * 19 + 41);
  const r2 = seeded(i * 19 + 73);
  const r3 = seeded(i * 19 + 109);
  const vIdx = Math.floor(r1 * totalVerts);
  const v3 = vIdx * 3;
  const isRight = vIdx >= left.vertexCount;
  const hemiCenterX = isRight ? 0.44 : -0.44;
  const hemiCenterY = -0.02;
  const hemiCenterZ = 0.04;

  // Bias density between mid-cavity and sub-cortical zone (0.20..0.95) for rich internal depth
  const shellBlend = 0.20 + Math.pow(r2, 0.72) * 0.75;
  const px = hemiCenterX + (rawPositions[v3] - hemiCenterX) * shellBlend + (r3 - 0.5) * 0.09;
  const py = hemiCenterY + (rawPositions[v3 + 1] - hemiCenterY) * shellBlend + (seeded(i * 29 + 3) - 0.5) * 0.09;
  const pz = hemiCenterZ + (rawPositions[v3 + 2] - hemiCenterZ) * shellBlend + (seeded(i * 31 + 7) - 0.5) * 0.09;
  interiorParticlePos.push(Number(px.toFixed(4)), Number(py.toFixed(4)), Number(pz.toFixed(4)));
  interiorParticleMeta.push(
    Number((1.0 - shellBlend * 0.42).toFixed(3)),
    Number(seeded(i * 37 + 13).toFixed(3)),
    Number((0.76 + r3 * 0.98).toFixed(3)),
  );
}

const interiorLinePositions = [];
const interiorLineMeta = [];
const INTERNAL_TRACT_COUNT = 210;
for (let t = 0; t < INTERNAL_TRACT_COUNT; t++) {
  const hIdx = Math.floor(seeded(t * 67 + 19) * (hubPositions.length / 3)) * 3;
  const hx = hubPositions[hIdx] ?? 0.7;
  const hy = hubPositions[hIdx + 1] ?? 0.2;
  const hz = hubPositions[hIdx + 2] ?? 0.5;
  const hemiX = hx >= 0 ? 0.38 : -0.38;
  const coreOrigin = [
    hemiX * (0.34 + seeded(t * 23 + 3) * 0.65),
    -0.14 + (seeded(t * 23 + 9) - 0.5) * 0.54,
    (seeded(t * 23 + 17) - 0.5) * 0.72,
  ];
  const midPt = [
    (coreOrigin[0] + hx) * 0.5 + (seeded(t * 31 + 5) - 0.5) * 0.36,
    (coreOrigin[1] + hy) * 0.5 + 0.14 + (seeded(t * 31 + 11) - 0.5) * 0.26,
    (coreOrigin[2] + hz) * 0.5 + (seeded(t * 31 + 19) - 0.5) * 0.32,
  ];
  const targetSurface = [hx * 0.94, hy * 0.94, hz * 0.94];
  const sampled = sampleCatmullRomChain([coreOrigin, midPt, targetSurface], 8);
  const seed = seeded(t * 47 + 313);
  for (let k = 0; k < sampled.length - 1; k++) {
    pushSegment(
      interiorLinePositions,
      interiorLineMeta,
      sampled[k],
      sampled[k + 1],
      k / (sampled.length - 1),
      (k + 1) / (sampled.length - 1),
      seed,
      1,
    );
  }
}

// Layer 5 — 14x3 Braided Flowing Data Ribbons
const currentParticlePos = [];
const currentParticleTan = [];
const currentParticleMeta = [];
const RIBBON_COUNT = 14;
const STRANDS_PER_RIBBON = 3;
const PARTICLES_PER_STREAM = 56;

for (let r = 0; r < RIBBON_COUNT; r++) {
  const r1 = seeded(r * 83 + 17);
  const r2 = seeded(r * 83 + 41);
  const r3 = seeded(r * 83 + 67);

  const hubIdx = Math.floor(r1 * (hubPositions.length / 3)) * 3;
  const tx = hubPositions[hubIdx] ?? 0.6;
  const ty = hubPositions[hubIdx + 1] ?? 0.3;
  const tz = hubPositions[hubIdx + 2] ?? 0.6;
  const arcSign = r % 2 === 0 ? 1 : -1;

  const isSweepingRibbon = r % 3 !== 2;
  let ctrlPts;
  if (isSweepingRibbon) {
    const startY = (r2 - 0.5) * 4.2;
    const endY = -startY * 0.55 + arcSign * (0.65 + r3 * 0.9);
    ctrlPts = [
      [-6.8 + r1 * 1.4, startY, -2.1 + r3 * 1.8],
      [-2.8 + r2 * 1.1, startY * 0.5 + arcSign * 1.35, -0.7 + r1 * 1.1],
      [tx * 1.18 + (r3 - 0.5) * 0.65, ty * 1.12 - arcSign * 0.45, tz * 1.18 + 0.35],
      [3.8 + r1 * 3.1, endY, tz * 0.6 - 1.3],
    ];
  } else {
    const baseAng = Math.atan2(tz, tx);
    ctrlPts = [
      [Math.cos(baseAng - arcSign * 1.9) * (3.5 + r2 * 1.4), ty * 1.35 - arcSign * 0.9, Math.sin(baseAng - arcSign * 1.9) * (3.2 + r2)],
      [Math.cos(baseAng - arcSign * 0.95) * (2.55 + r1 * 0.45), ty * 1.18 + arcSign * 0.75, Math.sin(baseAng - arcSign * 0.95) * (2.55 + r1 * 0.45)],
      [Math.cos(baseAng - arcSign * 0.25) * 1.88, ty * 1.02 + arcSign * 0.22, Math.sin(baseAng - arcSign * 0.25) * 1.88],
      [tx * 1.04 + arcSign * 0.55, ty * 0.95 - arcSign * 0.6, tz * 1.04],
    ];
  }

  const masterPts = sampleCatmullRomChain(ctrlPts, 48);
  const streamSeed = seeded(r * 97 + 13);
  const baseSpeed = 0.20 + streamSeed * 0.14;

  for (let st = 0; st < STRANDS_PER_RIBBON; st++) {
    const strandOffset = st - 1;
    const lateralAmp = 0.085 + st * 0.015;
    const strandSpeed = baseSpeed * (0.94 + st * 0.055);
    const strandWeight = st === 1 ? 1.18 : 0.78;

    for (let p = 0; p < PARTICLES_PER_STREAM; p++) {
      const tNorm = p / (PARTICLES_PER_STREAM - 1);
      const idxFloat = tNorm * (masterPts.length - 1);
      const idx0 = Math.min(masterPts.length - 2, Math.floor(idxFloat));
      const frac = idxFloat - idx0;
      const a = masterPts[idx0];
      const b = masterPts[idx0 + 1];

      const txDir = b[0] - a[0];
      const tyDir = b[1] - a[1];
      const tzDir = b[2] - a[2];
      const len = Math.hypot(txDir, tyDir, tzDir) || 1;
      const nx = txDir / len;
      const ny = tyDir / len;
      const nz = tzDir / len;

      const bx = -nz;
      const by = 0.35;
      const bz = nx;
      const bLen = Math.hypot(bx, by, bz) || 1;
      const twist = Math.sin(tNorm * Math.PI * 3.0 + r * 1.4 + st * 2.094) * lateralAmp;
      const spread = strandOffset * 0.075 + twist;
      const yBraid = Math.cos(tNorm * Math.PI * 2.5 + st * 2.094) * 0.06;

      const px = a[0] + txDir * frac + (bx / bLen) * spread;
      const py = a[1] + tyDir * frac + (by / bLen) * spread + yBraid;
      const pz = a[2] + tzDir * frac + (bz / bLen) * spread;

      currentParticlePos.push(Number(px.toFixed(4)), Number(py.toFixed(4)), Number(pz.toFixed(4)));
      currentParticleTan.push(Number(nx.toFixed(3)), Number(ny.toFixed(3)), Number(nz.toFixed(3)));
      currentParticleMeta.push(
        Number(tNorm.toFixed(3)),
        Number(strandSpeed.toFixed(3)),
        Number(seeded(r * 500 + st * 100 + p).toFixed(3)),
        Number((strandWeight * (0.75 + seeded(r * 700 + p) * 0.55)).toFixed(3)),
      );
    }
  }
}

const roundArr = (arr, decimals = 4) =>
  Array.from(arr, (v) => Number(v.toFixed(decimals)));

const combinedFaces = new Int32Array(left.faces.length + right.faces.length);
combinedFaces.set(left.faces, 0);
for (let i = 0; i < right.faces.length; i++) {
  combinedFaces[left.faces.length + i] = right.faces[i] + left.vertexCount;
}

fs.mkdirSync(OUT_DIR, { recursive: true });

const proceduralPayload = {
  version: 5,
  seed: PROCEDURAL_SEED,
  license: "MIT / Original DATRONIX '27 Procedural Generation (Zero Third-Party Anatomical Data)",
  source:
    "Clean-room mathematical bilateral manifold (geodesic icosphere subdivision + analytic lobe SDF + multi-scale serpentine gyral ridges + synthetic cerebellum + internal thalamocortical tracts + callosal bridges)",
  vertexCount: totalVerts,
  hubCount: hubPositions.length / 3,
  primarySegments: primaryPositions.length / 6,
  secondarySegments: secondaryPositions.length / 6,
  interiorLineSegments: interiorLinePositions.length / 6,
  interiorParticleCount: interiorParticlePos.length / 3,
  ribbonCount: RIBBON_COUNT,
  ribbonStrandCount: RIBBON_COUNT * STRANDS_PER_RIBBON,
  ribbonPointsPerStrand: PARTICLES_PER_STREAM,
  currentParticleCount: currentParticlePos.length / 3,
  positions: roundArr(rawPositions, 4),
  normals: roundArr(allNormals, 3),
  sulc: roundArr(rawSulc, 3),
  hubPositions,
  hubNormals,
  hubSeeds,
  primaryPositions,
  primaryMeta,
  secondaryPositions,
  secondaryMeta,
  interiorLinePositions,
  interiorLineMeta,
  interiorParticlePos,
  interiorParticleMeta,
  currentParticlePos,
  currentParticleTan,
  currentParticleMeta,
};

const jsonPath = path.join(OUT_DIR, "neural-brain-procedural-v1.json");
fs.writeFileSync(jsonPath, JSON.stringify(proceduralPayload));

const shellPath = path.join(OUT_DIR, "neural-brain-procedural-shell-v1.json");
fs.writeFileSync(shellPath, JSON.stringify({ faces: Array.from(combinedFaces) }));

console.log("Generated refined procedural brain assets:", {
  jsonBytes: fs.statSync(jsonPath).size,
  shellBytes: fs.statSync(shellPath).size,
  vertexCount: proceduralPayload.vertexCount,
  faceTriangles: combinedFaces.length / 3,
  hubCount: proceduralPayload.hubCount,
  primarySegments: proceduralPayload.primarySegments,
  secondarySegments: proceduralPayload.secondarySegments,
  interiorLineSegments: proceduralPayload.interiorLineSegments,
  interiorParticleCount: proceduralPayload.interiorParticleCount,
  ribbonStrandCount: proceduralPayload.ribbonStrandCount,
  currentParticleCount: proceduralPayload.currentParticleCount,
});
