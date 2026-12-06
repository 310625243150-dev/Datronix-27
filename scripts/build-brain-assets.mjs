import fs from "node:fs";
import path from "node:path";

/**
 * DATRONIX '27 — Clean-Room Procedural Brain V2 Generator
 *
 * Original mathematical synthesis (deterministic seed 27022027; zero third-party datasets):
 *  - Watertight bilateral geodesic cerebral + cerebellar + brainstem base manifolds
 *  - Domain-warped 3D Voronoi/Worley F2-F1 cellular sulcal crevices & rounded gyral pillows
 *  - Parametric frontal dome, parietal arch, occipital pole, Sylvian cleft & temporal lobe
 *  - Continuous RK2 surface-tangent ODE neural spline tracing across R^3 / S^2 (no 60-deg grid zigzags)
 *  - Sub-cortical association tracts (arcuate/longitudinal/callosal), deep thalamocortical core & 14x3 data ribbons
 */

const OUT_DIR = path.resolve("public/assets/brain");
const PROCEDURAL_SEED = 27022027;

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

function hash3(ix, iy, iz, offsetSeed) {
  const n = ix * 15731 + iy * 789221 + iz * 1376312589 + offsetSeed * 31337;
  return [
    seeded(n * 0.001 + 1.13),
    seeded(n * 0.001 + 2.71),
    seeded(n * 0.001 + 4.39),
  ];
}

/**
 * 3D Domain-Warped Worley / Voronoi (F2 - F1) cellular folding field.
 * Produces rounded gyral cushions separated by continuous winding sulcal crevices.
 */
function worleyF2MinusF1(px, py, pz, scale, seedOffset) {
  const sx = px * scale;
  const sy = py * scale;
  const sz = pz * scale;
  const ix = Math.floor(sx);
  const iy = Math.floor(sy);
  const iz = Math.floor(sz);

  let d1 = 999.0;
  let d2 = 999.0;

  for (let dz = -1; dz <= 1; dz++) {
    for (let dy = -1; dy <= 1; dy++) {
      for (let dx = -1; dx <= 1; dx++) {
        const cx = ix + dx;
        const cy = iy + dy;
        const cz = iz + dz;
        const [rx, ry, rz] = hash3(cx, cy, cz, seedOffset);
        // Stretch cells subtly into oblong meandering cortical gyri
        const pxCell = cx + 0.14 + 0.72 * rx;
        const pyCell = cy + 0.14 + 0.72 * ry;
        const pzCell = cz + 0.14 + 0.72 * rz;
        const ddx = pxCell - sx;
        const ddy = pyCell - sy;
        const ddz = pzCell - sz;
        const dist = Math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz);
        if (dist < d1) {
          d2 = d1;
          d1 = dist;
        } else if (dist < d2) {
          d2 = dist;
        }
      }
    }
  }
  return d2 - d1;
}

/**
 * Evaluates anatomical cortical sulci & gyri height/curvature at a point (x, y, z).
 * Combines warped primary sulcal Voronoi boundaries, secondary sulci, and central/parietal fold directional bias.
 */
function evaluateCorticalFolds(x, y, z, side) {
  const asym = side > 0 ? 0.37 : -0.53;
  // Smooth multi-scale curl warp turns straight boundaries into sinuous serpentine gyri
  const wx =
    x +
    0.16 * Math.sin(y * 3.8 + z * 2.9 + asym) +
    0.05 * Math.cos(z * 6.1 - y * 4.7 - asym);
  const wy =
    y +
    0.16 * Math.cos(z * 3.6 - x * 3.4 - asym) +
    0.05 * Math.sin(x * 6.3 + z * 4.5 + asym);
  const wz =
    z +
    0.16 * Math.sin(x * 3.5 + y * 4.1 + asym * 0.7) +
    0.05 * Math.cos(y * 5.9 - x * 4.8);

  const edgePrimary = worleyF2MinusF1(wx, wy, wz, 2.35, side > 0 ? 17 : 83);
  const edgeSecondary = worleyF2MinusF1(
    wx * 1.12 + 0.42,
    wy * 1.12 - 0.31,
    wz * 1.12 + 0.19,
    3.65,
    side > 0 ? 193 : 271,
  );

  // Broad, gently convex gyral crowns separated by smooth U-shaped sulcal trenches (no spiky cones)
  const sulcusCrease1 = Math.pow(1.0 - smoothstep(0.0, 0.31, edgePrimary), 1.5);
  const sulcusCrease2 = Math.pow(1.0 - smoothstep(0.0, 0.25, edgeSecondary), 1.5);

  // Serpentine ribbon crease for elongated lateral/frontal gyral convolutions
  const ribbonField =
    Math.sin(wx * 4.5 + Math.cos(wy * 3.8 + asym)) +
    0.60 * Math.cos(wz * 4.3 - Math.sin(wx * 3.5 - asym));
  const ribbonSulcus = Math.pow(
    1.0 - smoothstep(0.0, 0.42, Math.abs(ribbonField)),
    1.55,
  );

  // Subtle oblique central sulcus descending across dorsolateral cortex
  const centralTargetZ = 0.06 + 0.22 * clamp(y, -0.2, 0.8);
  const centralSulcus =
    Math.exp(-Math.pow((z - centralTargetZ) / 0.085, 2)) *
    smoothstep(-0.02, 0.65, y) *
    smoothstep(0.10, 0.48, Math.abs(x));

  const combinedDepth = clamp(
    Math.max(sulcusCrease1 * 0.76, ribbonSulcus * 0.62) +
      sulcusCrease2 * 0.24 +
      centralSulcus * 0.32,
    0,
    1,
  );
  // 1.0 = broad rounded gyral crown, 0.0 = recessed sulcus groove
  const sulcScalar = clamp(1.0 - combinedDepth, 0, 1);
  // Gentle anatomical relief (+0.012 crown cushion down to -0.044 smooth sulcal trench)
  const disp = 0.012 - combinedDepth * 0.056;
  return { disp, sulc: sulcScalar };
}

/**
 * Pure mathematical sculpt of a cerebral hemisphere (Y-up, +Z anterior/frontal, +X right).
 * Neuroanatomical proportions: wide bilateral crown (~1.72 W : ~1.40 H : ~2.24 L).
 */
function sculptCerebralPoint(sx, sy, sz, side) {
  // 1. Balanced cranial ellipsoid: wider parietal-frontal breadth, realistic dorsal arch
  let x = sx * 0.80;
  let y = sy * 0.68;
  let z = sz * 1.14;

  // 2. Crisp anatomical longitudinal fissure separating left and right hemispheres
  const medial = side > 0 ? -sx : sx;
  if (medial > -0.18) {
    const flatW = smoothstep(-0.18, 0.72, medial);
    x *= 1.0 - 0.86 * flatW;
  }
  const dorsalChamfer = smoothstep(-0.1, 0.85, sy) * smoothstep(0.0, 0.50, Math.abs(sx));
  x += side * (0.042 + 0.036 * (1.0 - dorsalChamfer));

  // 3. Rounded frontal lobe (convex forehead, gentle taper toward frontal pole, flat orbital base)
  const frontalMask = smoothstep(0.08, 1.0, sz);
  x *= 1.0 - 0.18 * Math.pow(frontalMask, 1.45);
  y -= 0.04 * Math.pow(frontalMask, 1.4);
  if (sz > 0.12 && sy < -0.10) {
    const orbW = smoothstep(0.12, 0.90, sz) * smoothstep(-0.10, -0.95, sy);
    y += 0.21 * orbW;
  }

  // 4. Broad parietal dome & lateral fullness (eliminates narrow pear silhouette)
  const parietalArch =
    smoothstep(0.0, 0.92, sy) * Math.exp(-Math.pow((sz + 0.08) / 0.82, 2));
  y += 0.08 * parietalArch;
  x *= 1.0 + 0.09 * smoothstep(-0.35, 0.45, sy) * Math.exp(-Math.pow((sz + 0.14) / 0.72, 2));

  // 5. Rounded Occipital Lobe curving cleanly above sub-occipital cerebellar tentorium
  const occMask = smoothstep(-0.20, -1.0, sz);
  x *= 1.0 - 0.26 * Math.pow(occMask, 1.35);
  y += 0.06 * occMask;
  if (sz < -0.08 && sy < 0.02) {
    const tentorium = smoothstep(-0.08, -0.92, sz) * smoothstep(0.02, -0.95, sy);
    y += 0.36 * tentorium;
  }

  // 6. Smooth Temporal Lobe curving forward & downward below the Sylvian fissure
  const latMask = smoothstep(0.16, 0.80, Math.abs(sx));
  const tempZ = Math.exp(-Math.pow((sz - 0.02) / 0.48, 2));
  const tempY = smoothstep(0.12, -0.68, sy);
  const temporal = latMask * tempZ * tempY;
  x += side * 0.11 * temporal;
  y -= 0.14 * temporal;
  z += 0.14 * temporal;

  // 7. Distinct oblique Sylvian (Lateral) Fissure dividing operculum and temporal lobe
  const sylvianY = -0.10 + 0.24 * smoothstep(0.45, -0.45, sz);
  const sylvianGroove =
    latMask *
    Math.exp(-Math.pow((sy - sylvianY) / 0.075, 2)) *
    smoothstep(-0.48, -0.12, sz) *
    smoothstep(0.56, 0.16, sz);
  x -= side * 0.11 * sylvianGroove;
  y += 0.015 * sylvianGroove;

  // 8. Apply domain-warped meandering cortical folds & rounded gyral cushions
  const folds = evaluateCorticalFolds(x, y, z, side);
  const outX = x - side * 0.38;
  const outY = y;
  const outZ = z;
  const rLen = Math.hypot(outX, outY, outZ) || 1;
  const wallCalm = 1.0 - smoothstep(-0.05, 0.60, medial) * 0.78;
  const effDisp = folds.disp * wallCalm;

  x += (outX / rLen) * effDisp;
  y += (outY / rLen) * effDisp;
  z += (outZ / rLen) * effDisp;

  const sulc = clamp(folds.sulc - sylvianGroove * 0.55, 0, 1);
  return { pos: [x, y, z], sulc };
}

/**
 * Compact, finely-grooved twin cerebellar hemispheres nestled tucked inside
 * the posterior sub-occipital tentorium.
 */
function sculptCerebellarPoint(sx, sy, sz, side) {
  let x = sx * 0.27 + side * 0.20;
  let y = sy * 0.19 - 0.37;
  let z = sz * 0.26 - 0.50;

  if (sy > 0.10) {
    y -= 0.05 * (sy - 0.10);
    z -= 0.03 * (sy - 0.10);
  }
  const medial = side > 0 ? -sx : sx;
  if (medial > 0.1) {
    x *= 1.0 - 0.22 * smoothstep(0.1, 0.9, medial);
  }
  // Subtle organic horizontal cerebellar folia (gentle ripple, no deep screw threads)
  const foliaPhase = sy * 32.0 + sz * 7.5 + 0.45 * Math.sin(sx * 4.2);
  const folia = 0.5 + 0.5 * Math.sin(foliaPhase);
  const notch = -0.0055 * (1.0 - folia);
  x += sx * notch;
  y += sy * notch * 0.7;
  z += sz * notch;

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

// 1. Build clean-room bilateral mesh (order 5 cerebral = 10,242 + order 4 cerebellar = 2,562 per side -> 25,608 total vertices)
const cerebralGeo = buildIcosphere(5);
const cerebellarGeo = buildIcosphere(4);

const left = buildHemisphereSurface(cerebralGeo, cerebellarGeo, -1);
const right = buildHemisphereSurface(cerebralGeo, cerebellarGeo, 1);

const totalVerts = left.vertexCount + right.vertexCount;
const rawPositions = new Float32Array(totalVerts * 3);
const rawSulc = new Float32Array(totalVerts);

rawPositions.set(left.positions, 0);
rawPositions.set(right.positions, left.vertexCount * 3);
rawSulc.set(left.sulc, 0);
rawSulc.set(right.sulc, left.vertexCount);

// Compute centering & normalization parameters cleanly (reused by continuous spline evaluator!)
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

function toWorld(rawPt) {
  return [
    (rawPt[0] - cx) * normScale,
    (rawPt[1] - cy) * normScale,
    (rawPt[2] - cz) * normScale,
  ];
}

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

// Continuous analytic normal estimate on S^2 for buttery-smooth surface curve offsetting
function evalContinuousBrainPoint(sx, sy, sz, side, isCerebellum, liftNorm = 0.024) {
  const fn = isCerebellum ? sculptCerebellarPoint : sculptCerebralPoint;
  const center = toWorld(fn(sx, sy, sz, side).pos);
  const sulc = fn(sx, sy, sz, side).sulc;
  if (liftNorm === 0) return { pos: center, sulc };

  // Compute radial-blended outward offset so points hover smoothly outside sculpted ridges
  const dx = center[0] - side * 0.25;
  const dy = center[1] - (isCerebellum ? -0.75 : 0.0);
  const dz = center[2] - (isCerebellum ? -0.95 : 0.0);
  const l = Math.hypot(dx, dy, dz) || 1;
  return {
    pos: [center[0] + (dx / l) * liftNorm, center[1] + (dy / l) * liftNorm, center[2] + (dz / l) * liftNorm],
    sulc,
  };
}

/**
 * Iso-Cortical Gyral Flow Field on S^2 (N × ∇sulc).
 * Integrates along actual meandering gyral crests and sulcal walls so filaments
 * trace organic convolutions instead of wrapping like straight sphere cords.
 */
function sampleCorticalContourFlow(sx, sy, sz, side, seedPhase, prevDir, isCerebellum) {
  const fn = isCerebellum ? sculptCerebellarPoint : sculptCerebralPoint;
  // Construct smooth tangent frame (u, v) at unit sphere direction s
  const refX = Math.abs(sy) < 0.9 ? 0 : 1;
  const refY = Math.abs(sy) < 0.9 ? 1 : 0;
  let ux = refY * sz;
  let uy = -refX * sz;
  let uz = refX * sy - refY * sx;
  const uLen = Math.hypot(ux, uy, uz) || 1;
  ux /= uLen; uy /= uLen; uz /= uLen;
  const vx = sy * uz - sz * uy;
  const vy = sz * ux - sx * uz;
  const vz = sx * uy - sy * ux;

  const eps = 0.025;
  const norm = (ax, ay, az) => {
    const l = Math.hypot(ax, ay, az) || 1;
    return [ax / l, ay / l, az / l];
  };
  const spU = norm(sx + eps * ux, sy + eps * uy, sz + eps * uz);
  const smU = norm(sx - eps * ux, sy - eps * uy, sz - eps * uz);
  const spV = norm(sx + eps * vx, sy + eps * vy, sz + eps * vz);
  const smV = norm(sx - eps * vx, sy - eps * vy, sz - eps * vz);

  const gU = (fn(spU[0], spU[1], spU[2], side).sulc - fn(smU[0], smU[1], smU[2], side).sulc) / (2 * eps);
  const gV = (fn(spV[0], spV[1], spV[2], side).sulc - fn(smV[0], smV[1], smV[2], side).sulc) / (2 * eps);

  // Tangent perpendicular to ∇sulc along iso-contour: (+gV * u - gU * v)
  let fx = gV * ux - gU * vx;
  let fy = gV * uy - gU * vy;
  let fz = gV * uz - gU * vz;

  // Keep continuous orientation along prevDir so streamlines never fold backward at saddles
  if (prevDir) {
    if (fx * prevDir[0] + fy * prevDir[1] + fz * prevDir[2] < 0) {
      fx = -fx; fy = -fy; fz = -fz;
    }
  }

  // Blend gentle organic curl carrier so flat gyral plateaus continue flowing smoothly
  const cX = Math.cos(sy * 3.4 - sz * 2.7 + seedPhase);
  const cY = Math.sin(sz * 3.2 + sx * 2.9 - seedPhase * 0.6);
  const cZ = Math.cos(sx * 3.1 + sy * 2.6 + seedPhase * 0.4);
  const cDot = cX * sx + cY * sy + cZ * sz;
  let dx = cX - sx * cDot;
  let dy = cY - sy * cDot;
  let dz = cZ - sz * cDot;
  const dLen = Math.hypot(dx, dy, dz) || 1;
  dx /= dLen; dy /= dLen; dz /= dLen;
  if (prevDir && dx * prevDir[0] + dy * prevDir[1] + dz * prevDir[2] < 0) {
    dx = -dx; dy = -dy; dz = -dz;
  }

  const fLen = Math.hypot(fx, fy, fz);
  const foldWeight = clamp(fLen * 0.45, 0.0, 0.85);
  if (fLen > 1e-4) {
    fx /= fLen; fy /= fLen; fz /= fLen;
  } else {
    fx = dx; fy = dy; fz = dz;
  }

  let rx = fx * foldWeight + dx * (1.0 - foldWeight * 0.72);
  let ry = fy * foldWeight + dy * (1.0 - foldWeight * 0.72);
  let rz = fz * foldWeight + dz * (1.0 - foldWeight * 0.72);
  const rDot = rx * sx + ry * sy + rz * sz;
  rx -= sx * rDot; ry -= sy * rDot; rz -= sz * rDot;
  const rLen = Math.hypot(rx, ry, rz) || 1;
  return [rx / rLen, ry / rLen, rz / rLen];
}

const primaryPositions = [];
const primaryMeta = [];
const secondaryPositions = [];
const secondaryMeta = [];
const hubPositions = [];
const hubNormals = [];
const hubSeeds = [];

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

/**
 * Trace continuous RK2 spherical ODE streamlines hugging anatomical cortical convolutions.
 */
function traceContinuousStreamlines(side, count, stepCount, stepSize, seedOffset, isPrimary, isRidge, isCerebellum = false) {
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < count; i++) {
    const y0 = 1 - ((i + 0.5 + (seeded(i * 19 + seedOffset) - 0.5) * 0.35) / count) * 2;
    const r0 = Math.sqrt(Math.max(0, 1 - clamp(y0, -0.96, 0.96) * clamp(y0, -0.96, 0.96)));
    const theta0 = i * goldenAngle + seedOffset * 0.17;
    let sx = Math.cos(theta0) * r0;
    let sy = clamp(y0, -0.96, 0.96);
    let sz = Math.sin(theta0) * r0;

    // Keep streamlines mostly on outer/lateral/dorsal convex cortex (only 12% on inner sagittal medial wall)
    const isMedial = (side > 0 && sx < -0.25) || (side < 0 && sx > 0.25);
    if (isMedial && i % 7 !== 0) {
      sx = -sx;
    }

    const seedPhase = seeded(i * 47 + seedOffset) * 12.56;
    const pts = [];
    let prevDir = null;

    // Blend outer gyral ribbon height (+0.012..+0.024) with sub-cortical depth (-0.018)
    const radialLayer = isRidge ? 0.022 : isPrimary ? 0.012 : -0.020;
    for (let s = 0; s < stepCount; s++) {
      const evaluated = evalContinuousBrainPoint(sx, sy, sz, side, isCerebellum, radialLayer);
      pts.push(evaluated.pos);

      const t1 = sampleCorticalContourFlow(sx, sy, sz, side, seedPhase, prevDir, isCerebellum);
      const mx = sx + t1[0] * (stepSize * 0.5);
      const my = sy + t1[1] * (stepSize * 0.5);
      const mz = sz + t1[2] * (stepSize * 0.5);
      const ml = Math.hypot(mx, my, mz) || 1;
      const t2 = sampleCorticalContourFlow(mx / ml, my / ml, mz / ml, side, seedPhase, t1, isCerebellum);
      prevDir = t2;

      sx += t2[0] * stepSize;
      sy += t2[1] * stepSize;
      sz += t2[2] * stepSize;
      const nl = Math.hypot(sx, sy, sz) || 1;
      sx /= nl; sy /= nl; sz /= nl;
    }

    const sampled = sampleCatmullRomChain(pts, isPrimary || isRidge ? 2 : 1);
    const seed = seeded(i * 43 + seedOffset + 11);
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

    if (isPrimary && !isRidge && hubPositions.length / 3 < 460) {
      const knot = sampled[Math.floor(sampled.length * 0.5)];
      const endPt = sampled[sampled.length - 1];
      for (const hp of [knot, endPt]) {
        if (hp && hubPositions.length / 3 < 460) {
          const l = Math.hypot(hp[0], hp[1], hp[2]) || 1;
          hubPositions.push(Number(hp[0].toFixed(4)), Number(hp[1].toFixed(4)), Number(hp[2].toFixed(4)));
          hubNormals.push(Number((hp[0] / l).toFixed(3)), Number((hp[1] / l).toFixed(3)), Number((hp[2] / l).toFixed(3)));
          hubSeeds.push(Number(seeded(hubPositions.length + 501).toFixed(3)));
        }
      }
    }
  }
}

// Trace compact, meandering cortical + cerebellar fold filaments
traceContinuousStreamlines(-1, 145, 16, 0.062, 120, true, false, false);
traceContinuousStreamlines(1, 145, 16, 0.062, 4200, true, false, false);

// Gyral ridge accent trunks (kind = 2)
traceContinuousStreamlines(-1, 52, 18, 0.056, 18100, true, true, false);
traceContinuousStreamlines(1, 52, 18, 0.056, 22100, true, true, false);

// Secondary intricate association meshwork & sub-cortical depth lines hugging gyri
traceContinuousStreamlines(-1, 240, 12, 0.055, 8100, false, false, false);
traceContinuousStreamlines(1, 240, 12, 0.055, 12100, false, false, false);

// Cerebellar horizontal folia curves (tightly wrapped around left & right cerebellum lobes)
for (const side of [-1, 1]) {
  for (let f = 0; f < 28; f++) {
    const latT = -0.68 + (f / 27) * 1.36;
    const pts = [];
    for (let a = 0; a <= 14; a++) {
      const ang = -Math.PI * 0.85 + (a / 14) * Math.PI * 1.7;
      const sy = clamp(latT + Math.sin(ang * 2.0 + f) * 0.04, -0.92, 0.92);
      const r = Math.sqrt(Math.max(0.05, 1 - sy * sy));
      const sx = Math.sin(ang) * r;
      const sz = Math.cos(ang) * r;
      pts.push(evalContinuousBrainPoint(sx, sy, sz, side, true, 0.012).pos);
    }
    const sampled = sampleCatmullRomChain(pts, 2);
    const seed = seeded(f * 37 + (side > 0 ? 900 : 300));
    const usePrimaryCereb = f % 2 === 0;
    const posTarget = usePrimaryCereb ? primaryPositions : secondaryPositions;
    const metaTarget = usePrimaryCereb ? primaryMeta : secondaryMeta;
    const kindFlag = usePrimaryCereb ? 2 : 0;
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
  }
}

// Arched Corpus Callosum Inter-Hemispheric Bridges (kind = 1)
for (let b = 0; b < 76; b++) {
  const u = (b / 75) * 1.65 - 0.82; // Anterior to posterior span across corpus callosum
  const yArch = 0.08 + Math.cos(u * 1.35) * 0.36;
  const xSpan = 0.14 + seeded(b * 29 + 11) * 0.34;
  const zPos = u * 0.95;
  const ctrl = [
    [-xSpan, yArch - 0.06, zPos],
    [-xSpan * 0.4, yArch + 0.10, zPos],
    [0, yArch + 0.16, zPos],
    [xSpan * 0.4, yArch + 0.10, zPos],
    [xSpan, yArch - 0.06, zPos],
  ];
  const sampled = sampleCatmullRomChain(ctrl, 4);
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

// Layer 2 — Rich Deep Volumetric Network Inside the Brain (4,800 interior nodes + 190 curved internal longitudinal/thalamocortical fibres)
const interiorParticlePos = [];
const interiorParticleMeta = [];
const INTERIOR_PARTICLE_COUNT = 4800;
for (let i = 0; i < INTERIOR_PARTICLE_COUNT; i++) {
  const r1 = seeded(i * 19 + 41);
  const r2 = seeded(i * 19 + 73);
  const r3 = seeded(i * 19 + 109);
  const vIdx = Math.floor(r1 * totalVerts);
  const v3 = vIdx * 3;
  const isRight = vIdx >= left.vertexCount;
  const hemiCenterX = isRight ? 0.38 : -0.38;
  const hemiCenterY = -0.02;
  const hemiCenterZ = 0.04;

  // Stratified shell dispersion across inner white-matter volume (0.22..0.94)
  const shellBlend = 0.22 + Math.pow(r2, 0.72) * 0.72;
  const px = hemiCenterX + (rawPositions[v3] - hemiCenterX) * shellBlend + (r3 - 0.5) * 0.08;
  const py = hemiCenterY + (rawPositions[v3 + 1] - hemiCenterY) * shellBlend + (seeded(i * 29 + 3) - 0.5) * 0.08;
  const pz = hemiCenterZ + (rawPositions[v3 + 2] - hemiCenterZ) * shellBlend + (seeded(i * 31 + 7) - 0.5) * 0.08;
  interiorParticlePos.push(Number(px.toFixed(4)), Number(py.toFixed(4)), Number(pz.toFixed(4)));
  interiorParticleMeta.push(
    Number((1.0 - shellBlend * 0.42).toFixed(3)),
    Number(seeded(i * 37 + 13).toFixed(3)),
    Number((0.76 + r3 * 0.96).toFixed(3)),
  );
}

const interiorLinePositions = [];
const interiorLineMeta = [];
const INTERNAL_TRACT_COUNT = 190;
for (let t = 0; t < INTERNAL_TRACT_COUNT; t++) {
  const side = t % 2 === 0 ? -1 : 1;
  const hubAIdx = Math.floor(seeded(t * 67 + 19) * (hubPositions.length / 3)) * 3;
  const hubBIdx = Math.floor(seeded(t * 97 + 43) * (hubPositions.length / 3)) * 3;
  const ax = hubPositions[hubAIdx] ?? side * 0.6;
  const ay = hubPositions[hubAIdx + 1] ?? 0.2;
  const az = hubPositions[hubAIdx + 2] ?? 0.5;
  const bx = hubPositions[hubBIdx] ?? side * 0.5;
  const by = hubPositions[hubBIdx + 1] ?? -0.1;
  const bz = hubPositions[hubBIdx + 2] ?? -0.4;

  // Curve deep association tracts gracefully through the thalamic core
  const coreX = side * (0.28 + seeded(t * 23 + 3) * 0.35);
  const coreY = -0.08 + (seeded(t * 23 + 9) - 0.5) * 0.44;
  const coreZ = (seeded(t * 23 + 17) - 0.5) * 0.58;
  const sampled = sampleCatmullRomChain(
    [
      [ax * 0.88, ay * 0.88, az * 0.88],
      [coreX, coreY, coreZ],
      [bx * 0.86, by * 0.86, bz * 0.86],
    ],
    9,
  );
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
  version: 6,
  seed: PROCEDURAL_SEED,
  license: "MIT / Original DATRONIX '27 Procedural V2 Generation (Zero Third-Party Anatomical Data)",
  source:
    "Clean-room Procedural Brain V2 manifold (Voronoi F2-F1 cellular sulci + parametric lobe & Sylvian fissure sculpting + twin folia cerebellum + RK2 spherical curl splines + internal association bundles)",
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

console.log("Generated Procedural Brain V2 assets:", {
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
