import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const SOURCE_DIR =
  "C:/Users/Nirubanraaj/.gemini/antigravity/brain/ff7d1619-a7fd-4b7b-aa05-0cb2ae7b9946/scratch/fsaverage5";
const OUT_DIR = path.resolve("public/assets/brain");

function parseGiftiArrays(gzPath) {
  const xml = zlib.gunzipSync(fs.readFileSync(gzPath)).toString("utf8");
  const arrays = [];
  const regex = /<DataArray\s+([\s\S]*?)>[\s\S]*?<Data>([\s\S]*?)<\/Data>/g;
  let match;

  while ((match = regex.exec(xml)) !== null) {
    const attrs = match[1];
    const b64 = match[2].replace(/\s+/g, "");
    const intent = /Intent="([^"]+)"/.exec(attrs)?.[1] ?? "";
    const dim0 = Number(/Dim0="([^"]+)"/.exec(attrs)?.[1] ?? 0);
    const encoding = /Encoding="([^"]+)"/.exec(attrs)?.[1] ?? "";

    const raw = Buffer.from(b64, "base64");
    const decoded =
      encoding === "GZipBase64Binary"
        ? raw[0] === 0x1f && raw[1] === 0x8b
          ? zlib.gunzipSync(raw)
          : zlib.inflateSync(raw)
        : raw;

    arrays.push({ intent, dim0, buffer: decoded });
  }
  return arrays;
}

function bufferToFloat32(buf) {
  const out = new Float32Array(buf.byteLength / 4);
  for (let i = 0; i < out.length; i++) {
    out[i] = buf.readFloatLE(i * 4);
  }
  return out;
}

function bufferToInt32(buf) {
  const out = new Int32Array(buf.byteLength / 4);
  for (let i = 0; i < out.length; i++) {
    out[i] = buf.readInt32LE(i * 4);
  }
  return out;
}

function loadHemisphere(side) {
  const pialArrays = parseGiftiArrays(path.join(SOURCE_DIR, `pial_${side}.gii.gz`));
  const sulcArrays = parseGiftiArrays(path.join(SOURCE_DIR, `sulc_${side}.gii.gz`));
  const pointArr = pialArrays.find((a) => a.intent === "NIFTI_INTENT_POINTSET");
  const triArr = pialArrays.find((a) => a.intent === "NIFTI_INTENT_TRIANGLE");
  const sulcArr = sulcArrays[0];

  if (!pointArr || !triArr || !sulcArr) {
    throw new Error(`Missing GIfTI arrays for ${side} hemisphere`);
  }

  return {
    coords: bufferToFloat32(pointArr.buffer),
    faces: bufferToInt32(triArr.buffer),
    sulc: bufferToFloat32(sulcArr.buffer),
    vertexCount: pointArr.dim0,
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

function buildAdjacency(faces, vertexCount) {
  const adj = Array.from({ length: vertexCount }, () => []);
  for (let i = 0; i < faces.length; i += 3) {
    const v0 = faces[i];
    const v1 = faces[i + 1];
    const v2 = faces[i + 2];
    if (!adj[v0].includes(v1)) adj[v0].push(v1);
    if (!adj[v0].includes(v2)) adj[v0].push(v2);
    if (!adj[v1].includes(v0)) adj[v1].push(v0);
    if (!adj[v1].includes(v2)) adj[v1].push(v2);
    if (!adj[v2].includes(v0)) adj[v2].push(v0);
    if (!adj[v2].includes(v1)) adj[v2].push(v1);
  }
  return adj;
}

function seeded(seed) {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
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

const left = loadHemisphere("left");
const right = loadHemisphere("right");

const totalVerts = left.vertexCount + right.vertexCount;
const rawPositions = new Float32Array(totalVerts * 3);
const rawSulc = new Float32Array(totalVerts);

function writeHemiCoords(hemi, offsetVerts) {
  for (let i = 0; i < hemi.vertexCount; i++) {
    const s = i * 3;
    const d = (offsetVerts + i) * 3;
    rawPositions[d] = hemi.coords[s];
    rawPositions[d + 1] = hemi.coords[s + 2];
    rawPositions[d + 2] = hemi.coords[s + 1];
    rawSulc[offsetVerts + i] = hemi.sulc[i];
  }
}

writeHemiCoords(left, 0);
writeHemiCoords(right, left.vertexCount);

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

let minSulc = Infinity, maxSulc = -Infinity;
for (let i = 0; i < totalVerts; i++) {
  minSulc = Math.min(minSulc, rawSulc[i]);
  maxSulc = Math.max(maxSulc, rawSulc[i]);
}
const sulcNorm = new Float32Array(totalVerts);
for (let i = 0; i < totalVerts; i++) {
  const t = (rawSulc[i] - minSulc) / (maxSulc - minSulc || 1);
  sulcNorm[i] = Math.max(0, Math.min(1, 1 - t));
}

const adjLeft = buildAdjacency(left.faces, left.vertexCount);
const adjRight = buildAdjacency(right.faces, right.vertexCount);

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

function getElevatedPoint(vertIdx, lift = 0.025) {
  const i3 = vertIdx * 3;
  return [
    rawPositions[i3] + allNormals[i3] * lift,
    rawPositions[i3 + 1] + allNormals[i3 + 1] * lift,
    rawPositions[i3 + 2] + allNormals[i3 + 2] * lift,
  ];
}

function traceSmoothChain(adj, offset, seedOffset, chainCount, nodeHops, isPrimary) {
  const vCount = adj.length;
  for (let c = 0; c < chainCount; c++) {
    let curr = Math.floor(seeded(c * 19 + seedOffset) * vCount);
    for (let attempt = 0; attempt < 6; attempt++) {
      const cand = Math.floor(seeded(c * 31 + attempt * 7 + seedOffset) * vCount);
      if (sulcNorm[offset + cand] > sulcNorm[offset + curr]) curr = cand;
    }

    const visited = new Set([curr]);
    const lift = isPrimary ? 0.036 : 0.022;
    const chainPts = [getElevatedPoint(offset + curr, lift)];
    const startIdx = offset + curr;
    let dirX = 0, dirY = 0, dirZ = 0;

    for (let s = 0; s < nodeHops; s++) {
      const neighbors = adj[curr];
      if (!neighbors || neighbors.length === 0) break;

      let best = -1;
      let bestScore = -Infinity;
      const c3 = (offset + curr) * 3;

      for (let n = 0; n < neighbors.length; n++) {
        const cand = neighbors[n];
        if (visited.has(cand) && neighbors.length > 2) continue;

        const n3 = (offset + cand) * 3;
        const dx = rawPositions[n3] - rawPositions[c3];
        const dy = rawPositions[n3 + 1] - rawPositions[c3 + 1];
        const dz = rawPositions[n3 + 2] - rawPositions[c3 + 2];
        const len = Math.hypot(dx, dy, dz) || 1;

        const momentum = s > 0 ? (dx * dirX + dy * dirY + dz * dirZ) / len : 0;
        const gyralBias = sulcNorm[offset + cand] * (isPrimary ? 1.1 : 0.55);
        const jitter = seeded(c * 107 + s * 17 + n + seedOffset) * 0.25;
        const score = momentum * 0.92 + gyralBias + jitter;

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

    const sampled = sampleCatmullRomChain(chainPts, isPrimary ? 3 : 2);
    const seed = seeded(c * 43 + seedOffset + 11);
    const posTarget = isPrimary ? primaryPositions : secondaryPositions;
    const metaTarget = isPrimary ? primaryMeta : secondaryMeta;

    for (let k = 0; k < sampled.length - 1; k++) {
      pushSegment(
        posTarget,
        metaTarget,
        sampled[k],
        sampled[k + 1],
        k / (sampled.length - 1),
        (k + 1) / (sampled.length - 1),
        seed,
        0,
      );
    }

    if (isPrimary) {
      const endIdx = offset + curr;
      for (const hIdx of [startIdx, endIdx]) {
        if (!hubSeen.has(hIdx) && hubSeen.size < 460) {
          hubSeen.add(hIdx);
          const p = getElevatedPoint(hIdx, 0.044);
          const n3 = hIdx * 3;
          hubPositions.push(Number(p[0].toFixed(4)), Number(p[1].toFixed(4)), Number(p[2].toFixed(4)));
          hubNormals.push(Number(allNormals[n3].toFixed(3)), Number(allNormals[n3 + 1].toFixed(3)), Number(allNormals[n3 + 2].toFixed(3)));
          hubSeeds.push(Number(seeded(hIdx + 501).toFixed(3)));
        }
      }
    }
  }
}

// High-density Hybrid Neural Intelligence optical weave:
// 300 primary cortical trunks (~13,000+ segments) + 560 secondary filaments (~6,800 segments)
traceSmoothChain(adjLeft, 0, 120, 150, 14, true);
traceSmoothChain(adjRight, left.vertexCount, 4200, 150, 14, true);

traceSmoothChain(adjLeft, 0, 8100, 280, 7, false);
traceSmoothChain(adjRight, left.vertexCount, 12100, 280, 7, false);

// Outer Silhouette & Gyral Crest Optical Trunks (kind = 2 for brighter metallic gold optical weight)
function traceRidgeContour(adj, offset, seedOffset, chainCount, hops) {
  const vCount = adj.length;
  for (let c = 0; c < chainCount; c++) {
    let curr = Math.floor(seeded(c * 53 + seedOffset) * vCount);
    for (let attempt = 0; attempt < 10; attempt++) {
      const cand = Math.floor(seeded(c * 79 + attempt * 11 + seedOffset) * vCount);
      if (sulcNorm[offset + cand] > sulcNorm[offset + curr]) curr = cand;
    }
    const visited = new Set([curr]);
    const pts = [getElevatedPoint(offset + curr, 0.048)];
    let dirX = 0, dirY = 0, dirZ = 0;
    for (let s = 0; s < hops; s++) {
      const neighbors = adj[curr];
      if (!neighbors || neighbors.length === 0) break;
      let best = -1;
      let bestScore = -Infinity;
      const c3 = (offset + curr) * 3;
      for (let n = 0; n < neighbors.length; n++) {
        const cand = neighbors[n];
        if (visited.has(cand) && neighbors.length > 2) continue;
        const n3 = (offset + cand) * 3;
        const dx = rawPositions[n3] - rawPositions[c3];
        const dy = rawPositions[n3 + 1] - rawPositions[c3 + 1];
        const dz = rawPositions[n3 + 2] - rawPositions[c3 + 2];
        const len = Math.hypot(dx, dy, dz) || 1;
        const momentum = s > 0 ? (dx * dirX + dy * dirY + dz * dirZ) / len : 0;
        const ridgeScore = sulcNorm[offset + cand] * 1.45;
        const radialLen = Math.hypot(rawPositions[n3], rawPositions[n3 + 1], rawPositions[n3 + 2]);
        const score = momentum * 0.95 + ridgeScore + radialLen * 0.25;
        if (score > bestScore) { bestScore = score; best = cand; }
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
      pts.push(getElevatedPoint(offset + curr, 0.048));
    }
    if (pts.length < 4) continue;
    const sampled = sampleCatmullRomChain(pts, 3);
    const seed = seeded(c * 61 + seedOffset);
    for (let k = 0; k < sampled.length - 1; k++) {
      pushSegment(primaryPositions, primaryMeta, sampled[k], sampled[k + 1], k / (sampled.length - 1), (k + 1) / (sampled.length - 1), seed, 2);
    }
  }
}

traceRidgeContour(adjLeft, 0, 18100, 44, 15);
traceRidgeContour(adjRight, left.vertexCount, 22100, 44, 15);

// Arched Corpus Callosum & Thalamic Inter-Hemispheric Bridges (kind = 1)
const leftMedial = [];
const rightMedial = [];
for (let i = 0; i < left.vertexCount; i++) {
  const x = rawPositions[i * 3], y = rawPositions[i * 3 + 1];
  if (x > -0.45 && x < 0.05 && y > -0.35 && y < 0.6) leftMedial.push(i);
}
for (let i = 0; i < right.vertexCount; i++) {
  const idx = left.vertexCount + i;
  const x = rawPositions[idx * 3], y = rawPositions[idx * 3 + 1];
  if (x >= -0.05 && x < 0.45 && y > -0.35 && y < 0.6) rightMedial.push(idx);
}

for (let b = 0; b < 64; b++) {
  const li = leftMedial[Math.floor(seeded(b * 23 + 900) * leftMedial.length)];
  const lx = rawPositions[li * 3], ly = rawPositions[li * 3 + 1], lz = rawPositions[li * 3 + 2];
  let bestR = rightMedial[0], bestD = Infinity;
  for (let r = 0; r < rightMedial.length; r += 3) {
    const ri = rightMedial[r];
    const d = Math.hypot(rawPositions[ri * 3 + 1] - ly, rawPositions[ri * 3 + 2] - lz);
    if (d < bestD) { bestD = d; bestR = ri; }
  }
  const rx = rawPositions[bestR * 3], ry = rawPositions[bestR * 3 + 1], rz = rawPositions[bestR * 3 + 2];
  const mx = (lx + rx) / 2;
  const my = (ly + ry) / 2 + 0.14;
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

// Layer 2 & 1 Internal Volumetric Core: 2,600 volumetric data particles + 96 internal optical tract fibres
const interiorParticlePos = [];
const interiorParticleMeta = []; // [depthWeight, seed, size]
const INTERIOR_PARTICLE_COUNT = 2600;
for (let i = 0; i < INTERIOR_PARTICLE_COUNT; i++) {
  const r1 = seeded(i * 19 + 41);
  const r2 = seeded(i * 19 + 73);
  const r3 = seeded(i * 19 + 109);
  const vIdx = Math.floor(r1 * totalVerts);
  const v3 = vIdx * 3;
  const isRight = vIdx >= left.vertexCount;
  const hemiCenterX = isRight ? 0.42 : -0.42;
  const hemiCenterY = -0.05;
  const hemiCenterZ = 0.0;
  // Stratified volumetric radial interpolation toward deep hemisphere core
  const shellBlend = 0.24 + Math.pow(r2, 0.72) * 0.66;
  const px = hemiCenterX + (rawPositions[v3] - hemiCenterX) * shellBlend + (r3 - 0.5) * 0.08;
  const py = hemiCenterY + (rawPositions[v3 + 1] - hemiCenterY) * shellBlend + (seeded(i * 29 + 3) - 0.5) * 0.08;
  const pz = hemiCenterZ + (rawPositions[v3 + 2] - hemiCenterZ) * shellBlend + (seeded(i * 31 + 7) - 0.5) * 0.08;
  interiorParticlePos.push(Number(px.toFixed(4)), Number(py.toFixed(4)), Number(pz.toFixed(4)));
  interiorParticleMeta.push(
    Number((1.0 - shellBlend * 0.5).toFixed(3)),
    Number(seeded(i * 37 + 13).toFixed(3)),
    Number((0.75 + r3 * 0.95).toFixed(3)),
  );
}

const interiorLinePositions = [];
const interiorLineMeta = [];
const INTERNAL_TRACT_COUNT = 96;
for (let t = 0; t < INTERNAL_TRACT_COUNT; t++) {
  const hIdx = Math.floor(seeded(t * 67 + 19) * (hubPositions.length / 3)) * 3;
  const hx = hubPositions[hIdx] ?? 0.7;
  const hy = hubPositions[hIdx + 1] ?? 0.2;
  const hz = hubPositions[hIdx + 2] ?? 0.5;
  const hemiX = hx >= 0 ? 0.36 : -0.36;
  const coreOrigin = [
    hemiX * (0.4 + seeded(t * 23 + 3) * 0.6),
    -0.18 + (seeded(t * 23 + 9) - 0.5) * 0.45,
    (seeded(t * 23 + 17) - 0.5) * 0.55,
  ];
  const midPt = [
    (coreOrigin[0] + hx) * 0.5 + (seeded(t * 31 + 5) - 0.5) * 0.32,
    (coreOrigin[1] + hy) * 0.5 + 0.14 + (seeded(t * 31 + 11) - 0.5) * 0.22,
    (coreOrigin[2] + hz) * 0.5 + (seeded(t * 31 + 19) - 0.5) * 0.28,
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

// Layer 5 — Coordinated Multi-Strand Flowing Data Ribbons:
// 14 curved master ribbons x 3 tightly braided parallel strands = 42 curved strands x 56 spline steps
const currentParticlePos = [];
const currentParticleTan = [];
const currentParticleMeta = []; // [phaseOffset, speed, seed, size]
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

  // Alternate sinuous peripheral inflow-to-outflow ribbons and orbital spiral ribbons (avoid straight wires)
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
    const strandOffset = st - 1; // -1, 0, +1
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

      // Cross perpendicular basis for sinuous multi-strand braiding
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

const v3Payload = {
  version: 4,
  source: "Modified derivative from FreeSurfer fsaverage5 cortical pial surface & sulcal depth (via Nilearn; see ASSET_LICENSES.md)",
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
  sulc: roundArr(sulcNorm, 3),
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

const jsonPath = path.join(OUT_DIR, "neural-brain-v3.json");
fs.writeFileSync(jsonPath, JSON.stringify(v3Payload));

const shellPath = path.join(OUT_DIR, "neural-brain-shell-v1.json");
fs.writeFileSync(shellPath, JSON.stringify({ faces: Array.from(combinedFaces) }));

console.log("Generated neural-brain-v3.json:", {
  jsonBytes: fs.statSync(jsonPath).size,
  vertexCount: v3Payload.vertexCount,
  hubCount: v3Payload.hubCount,
  primarySegments: v3Payload.primarySegments,
  secondarySegments: v3Payload.secondarySegments,
  interiorLineSegments: v3Payload.interiorLineSegments,
  interiorParticleCount: v3Payload.interiorParticleCount,
  ribbonStrandCount: v3Payload.ribbonStrandCount,
  currentParticleCount: v3Payload.currentParticleCount,
});
