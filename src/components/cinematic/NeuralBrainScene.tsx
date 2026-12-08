"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { DRACOLoader } from "three/examples/jsm/loaders/DRACOLoader.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import {
  createAnatomicalVolumeMaterial,
  createAtmosphericDustMaterial,
  createClusteredParticleMaterial,
  createCrimsonAuraMaterial,
  createDeepAtmosphereMaterial,
  createFlowingCurrentParticleMaterial,
  createInstancedSynapticHubMaterial,
  createMidgroundPulseMaterial,
  createOpticalRibbonMaterial,
  createTertiaryMicrofiberMaterial,
  type AnatomicalVolumeTextures,
} from "@/components/cinematic/brainShaders";
import {
  computeAdaptiveDpr,
  isIntegratedDesktopGpu,
  QUALITY_PROFILES,
  type RenderQualityTier,
} from "@/lib/quality-tiers";
import { getWebGLRendererHint } from "@/lib/webgl";
import sceneManifest from "../../../cinematic/scene-manifest.json";

interface SectionSlice {
  byteOffset: number;
  byteLength: number;
  count: number;
  stride: number;
}

interface NetworkMeta {
  version: string;
  heroCameraAlign: {
    threeCameraPos: number[];
    targetYawRad: number;
    targetPitchRad: number;
  };
  sections: {
    primarySegments: SectionSlice;
    branchSegments: SectionSlice;
    cerebStemSegments: SectionSlice;
    tertiarySegments: SectionSlice;
    streamSegments: SectionSlice;
    streamPackets: SectionSlice;
    hubs: SectionSlice;
    particles: SectionSlice;
  };
}

interface ParsedNetworkPayload {
  meta: NetworkMeta;
  primarySegments: Float32Array;
  branchSegments: Float32Array;
  cerebStemSegments: Float32Array;
  tertiarySegments: Float32Array;
  streamSegments: Float32Array;
  streamPackets: Float32Array;
  hubs: Float32Array;
  particles: Float32Array;
}

export interface NeuralBrainTelemetry {
  fps: number;
  avgFrameMs: number;
  p50FrameMs: number;
  p95FrameMs: number;
  particleCount: number;
  pathwayCount: number;
  tier: RenderQualityTier;
  dpr: number;
  framebufferWidth: number;
  framebufferHeight: number;
  drawCalls: number;
  triangles: number;
  lines: number;
  points: number;
  warmupMs: number;
  renderer: string;
}

interface NeuralBrainSceneProps {
  tier: RenderQualityTier;
  isMobileLayout: boolean;
  isLandscapeMobile: boolean;
  isActive: boolean;
  freezePointer?: boolean;
  pointerRef: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  onTierDowngrade?: (nextTier: RenderQualityTier) => void;
  onTelemetry?: (telemetry: NeuralBrainTelemetry) => void;
  onSceneReady?: () => void;
  onContextLost?: () => void;
  onContextRestored?: () => void;
}

function seeded(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

/**
 * Expand packed 12-float spline segment buffer into billboard ribbon strip BufferGeometry:
 *   [ax, ay, az, bx, by, bz, rA, rB, uA, uB, seed, kind]
 */
function buildBillboardRibbonGeometry(
  sources: Array<{ data: Float32Array; ratio: number }>,
): { geo: THREE.BufferGeometry; segmentCount: number } {
  let totalSegs = 0;
  const counts = sources.map(({ data, ratio }) => {
    const avail = Math.floor(data.length / 12);
    const take = Math.max(0, Math.min(avail, Math.floor(avail * ratio)));
    totalSegs += take;
    return take;
  });

  if (totalSegs === 0) {
    const empty = new THREE.BufferGeometry();
    empty.setAttribute("position", new THREE.BufferAttribute(new Float32Array(0), 3));
    return { geo: empty, segmentCount: 0 };
  }

  const vCount = totalSegs * 4;
  const pos = new Float32Array(vCount * 3);
  const otherPos = new Float32Array(vCount * 3);
  const side = new Float32Array(vCount);
  const radius = new Float32Array(vCount);
  const progress = new Float32Array(vCount);
  const seed = new Float32Array(vCount);
  const kind = new Float32Array(vCount);
  const indices = new Uint32Array(totalSegs * 6);

  let segOut = 0;
  for (let g = 0; g < sources.length; g++) {
    const src = sources[g]!.data;
    const take = counts[g]!;
    for (let s = 0; s < take; s++) {
      const b = s * 12;
      const ax = src[b]!;
      const ay = src[b + 1]!;
      const az = src[b + 2]!;
      const bx = src[b + 3]!;
      const by = src[b + 4]!;
      const bz = src[b + 5]!;
      const rA = src[b + 6]!;
      const rB = src[b + 7]!;
      const uA = src[b + 8]!;
      const uB = src[b + 9]!;
      const sd = src[b + 10]!;
      const kd = src[b + 11]!;

      const v0 = segOut * 4;
      const p0 = v0 * 3;
      // v0: A-, v1: A+, v2: B+, v3: B-
      pos[p0] = ax; pos[p0 + 1] = ay; pos[p0 + 2] = az;
      pos[p0 + 3] = ax; pos[p0 + 4] = ay; pos[p0 + 5] = az;
      pos[p0 + 6] = bx; pos[p0 + 7] = by; pos[p0 + 8] = bz;
      pos[p0 + 9] = bx; pos[p0 + 10] = by; pos[p0 + 11] = bz;

      otherPos[p0] = bx; otherPos[p0 + 1] = by; otherPos[p0 + 2] = bz;
      otherPos[p0 + 3] = bx; otherPos[p0 + 4] = by; otherPos[p0 + 5] = bz;
      otherPos[p0 + 6] = ax; otherPos[p0 + 7] = ay; otherPos[p0 + 8] = az;
      otherPos[p0 + 9] = ax; otherPos[p0 + 10] = ay; otherPos[p0 + 11] = az;

      side[v0] = -1; side[v0 + 1] = 1; side[v0 + 2] = 1; side[v0 + 3] = -1;
      radius[v0] = rA; radius[v0 + 1] = rA; radius[v0 + 2] = rB; radius[v0 + 3] = rB;
      progress[v0] = uA; progress[v0 + 1] = uA; progress[v0 + 2] = uB; progress[v0 + 3] = uB;
      seed[v0] = sd; seed[v0 + 1] = sd; seed[v0 + 2] = sd; seed[v0 + 3] = sd;
      kind[v0] = kd; kind[v0 + 1] = kd; kind[v0 + 2] = kd; kind[v0 + 3] = kd;

      const i0 = segOut * 6;
      indices[i0] = v0;
      indices[i0 + 1] = v0 + 1;
      indices[i0 + 2] = v0 + 2;
      indices[i0 + 3] = v0;
      indices[i0 + 4] = v0 + 2;
      indices[i0 + 5] = v0 + 3;

      segOut += 1;
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aOtherPos", new THREE.BufferAttribute(otherPos, 3));
  geo.setAttribute("aSide", new THREE.BufferAttribute(side, 1));
  geo.setAttribute("aRadius", new THREE.BufferAttribute(radius, 1));
  geo.setAttribute("aProgress", new THREE.BufferAttribute(progress, 1));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  geo.setAttribute("aKind", new THREE.BufferAttribute(kind, 1));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  geo.computeBoundingSphere();

  return { geo, segmentCount: totalSegs };
}

function buildTertiaryLineGeometry(
  data: Float32Array,
  ratio: number,
): { geo: THREE.BufferGeometry; segmentCount: number } {
  const avail = Math.floor(data.length / 9);
  const segCount = Math.max(0, Math.min(avail, Math.floor(avail * ratio)));
  if (segCount === 0) {
    const empty = new THREE.BufferGeometry();
    empty.setAttribute("position", new THREE.BufferAttribute(new Float32Array(0), 3));
    return { geo: empty, segmentCount: 0 };
  }

  const pos = new Float32Array(segCount * 6);
  const prog = new Float32Array(segCount * 2);
  const seed = new Float32Array(segCount * 2);

  for (let s = 0; s < segCount; s++) {
    const b = s * 9;
    const p6 = s * 6;
    pos[p6] = data[b]!; pos[p6 + 1] = data[b + 1]!; pos[p6 + 2] = data[b + 2]!;
    pos[p6 + 3] = data[b + 3]!; pos[p6 + 4] = data[b + 4]!; pos[p6 + 5] = data[b + 5]!;
    const d2 = s * 2;
    prog[d2] = data[b + 6]!;
    prog[d2 + 1] = data[b + 7]!;
    const sd = data[b + 8]!;
    seed[d2] = sd;
    seed[d2 + 1] = sd;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aProgress", new THREE.BufferAttribute(prog, 1));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  geo.computeBoundingSphere();
  return { geo, segmentCount: segCount };
}

function buildDustField(
  count: number,
  xSpan: number,
  ySpan: number,
  zMin: number,
  zMax: number,
  parallaxMin: number,
  parallaxMax: number,
  seedOffset: number,
): THREE.BufferGeometry {
  const safeCount = Math.max(0, count);
  const pos = new Float32Array(safeCount * 3);
  const seed = new Float32Array(safeCount);
  const tint = new Float32Array(safeCount);
  const depth = new Float32Array(safeCount);

  for (let i = 0; i < safeCount; i++) {
    const i3 = i * 3;
    const r1 = seeded(i * 5 + 1 + seedOffset);
    const r2 = seeded(i * 5 + 2 + seedOffset);
    const r3 = seeded(i * 5 + 3 + seedOffset);
    pos[i3] = (r1 - 0.5) * xSpan;
    pos[i3 + 1] = (r2 - 0.5) * ySpan;
    pos[i3 + 2] = zMin + r3 * (zMax - zMin);
    seed[i] = r1;
    tint[i] = r2 > 0.66 ? 1 : 0;
    depth[i] = parallaxMin + r3 * (parallaxMax - parallaxMin);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  geo.setAttribute("aTint", new THREE.BufferAttribute(tint, 1));
  geo.setAttribute("aDepth", new THREE.BufferAttribute(depth, 1));
  geo.computeBoundingSphere();
  return geo;
}

/**
 * Generates batched layered curved golden data streams sweeping across the entire viewport
 * (upper-left, lower-left, center, and outer ultrawide edges), converging toward & arcing from the brain.
 */
function buildAmbientViewportStreams(streamCount: number, isMobileLayout: boolean): { geo: THREE.BufferGeometry; segmentCount: number } {
  const count = Math.max(0, streamCount);
  if (count === 0) {
    const empty = new THREE.BufferGeometry();
    empty.setAttribute("position", new THREE.BufferAttribute(new Float32Array(0), 3));
    return { geo: empty, segmentCount: 0 };
  }

  const segsPerStream = 28;
  const packed = new Float32Array(count * segsPerStream * 12);
  let out = 0;

  for (let i = 0; i < count; i++) {
    const r0 = seeded(i * 11 + 101);
    const r1 = seeded(i * 11 + 103);
    const r2 = seeded(i * 11 + 107);
    const r3 = seeded(i * 11 + 109);

    const anchorX = isMobileLayout ? 0.05 : 1.85;
    const anchorY = isMobileLayout ? 0.0 : 0.22;
    const arcBow = (r0 - 0.5) * (isMobileLayout ? 1.8 : 2.6);
    const yStart = (r1 - 0.5) * (isMobileLayout ? 5.0 : 6.4);
    const yEnd = (r2 - 0.5) * (isMobileLayout ? 4.8 : 6.2);
    const rimAngle = (i / count) * Math.PI * 2 + r3 * 0.4;

    // Monotonic left-to-right sweeping Catmull-Rom arcs (zero hairpin foldbacks)
    const p0 = new THREE.Vector3(
      isMobileLayout ? -3.4 - r1 * 1.4 : -9.8 - r1 * 3.2,
      yStart,
      -2.6 + r3 * 2.2,
    );
    const p1 = new THREE.Vector3(
      isMobileLayout ? -1.1 : -2.6 + r0 * 1.6,
      THREE.MathUtils.lerp(yStart, anchorY, 0.48) + arcBow,
      -0.9 + (r1 - 0.5) * 1.1,
    );
    const p2 = new THREE.Vector3(
      anchorX + Math.cos(rimAngle) * (isMobileLayout ? 0.65 : 1.05),
      anchorY + Math.sin(rimAngle) * (isMobileLayout ? 0.55 : 0.85),
      (r2 - 0.5) * 0.8,
    );
    const p3 = new THREE.Vector3(
      isMobileLayout ? 3.5 + r0 * 1.5 : anchorX + 4.4 + r0 * 5.8,
      yEnd,
      -2.2 + r2 * 2.4,
    );

    const curve = new THREE.CatmullRomCurve3([p0, p1, p2, p3]);
    const pts = curve.getPoints(segsPerStream);
    const baseRadius = isMobileLayout ? 0.00072 + r3 * 0.00045 : 0.00085 + r3 * 0.00065;

    for (let s = 0; s < segsPerStream; s++) {
      const a = pts[s]!;
      const b = pts[s + 1]!;
      const uA = s / segsPerStream;
      const uB = (s + 1) / segsPerStream;
      const taperA = Math.sin(uA * Math.PI);
      const taperB = Math.sin(uB * Math.PI);

      packed[out++] = a.x;
      packed[out++] = a.y;
      packed[out++] = a.z;
      packed[out++] = b.x;
      packed[out++] = b.y;
      packed[out++] = b.z;
      packed[out++] = baseRadius * (0.35 + 0.65 * taperA);
      packed[out++] = baseRadius * (0.35 + 0.65 * taperB);
      packed[out++] = uA;
      packed[out++] = uB;
      packed[out++] = r0;
      packed[out++] = 5.0; // Kind 5: Ambient curved viewport stream
    }
  }

  return buildBillboardRibbonGeometry([{ data: packed, ratio: 1.0 }]);
}

function buildMidgroundPulses(count: number, seedOffset: number): THREE.BufferGeometry {
  const safeCount = Math.max(0, count);
  const pos = new Float32Array(safeCount * 3);
  const anchor = new Float32Array(safeCount * 3);
  const lane = new Float32Array(safeCount);
  const speed = new Float32Array(safeCount);
  const seed = new Float32Array(safeCount);
  const size = new Float32Array(safeCount);

  for (let i = 0; i < safeCount; i++) {
    const r0 = seeded(i * 7 + 1 + seedOffset);
    const r1 = seeded(i * 7 + 2 + seedOffset);
    const r2 = seeded(i * 7 + 3 + seedOffset);
    const r3 = seeded(i * 7 + 4 + seedOffset);

    pos[i * 3] = r0; // Initial parametric progress along curve
    pos[i * 3 + 1] = 0;
    pos[i * 3 + 2] = 0;

    anchor[i * 3] = (r1 - 0.5) * 16.5;
    anchor[i * 3 + 1] = (r2 - 0.5) * 8.4;
    anchor[i * 3 + 2] = -3.4 + r3 * 2.8;

    lane[i] = r0;
    speed[i] = 0.045 + r3 * 0.075;
    seed[i] = r2;
    size[i] = 0.72 + r1 * 0.95;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aAnchor", new THREE.BufferAttribute(anchor, 3));
  geo.setAttribute("aLane", new THREE.BufferAttribute(lane, 1));
  geo.setAttribute("aSpeed", new THREE.BufferAttribute(speed, 1));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  geo.setAttribute("aSize", new THREE.BufferAttribute(size, 1));
  geo.computeBoundingSphere();
  return geo;
}

function SelectiveBloomRig({ resolutionScale = 1.0 }: { resolutionScale?: number }) {
  const { gl, scene, camera, size, viewport } = useThree();
  const composerRef = useRef<EffectComposer | null>(null);

  useEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = sceneManifest.lighting.exposure;

    const initialSize = gl.getSize(new THREE.Vector2());
    const composer = new EffectComposer(gl);
    const renderPass = new RenderPass(scene, camera);
    const bloomPass = new UnrealBloomPass(
      new THREE.Vector2(
        Math.max(1, Math.round(initialSize.x * gl.getPixelRatio() * resolutionScale)),
        Math.max(1, Math.round(initialSize.y * gl.getPixelRatio() * resolutionScale)),
      ),
      resolutionScale < 0.75 ? 0.21 : 0.24,
      0.34,
      0.90,
    );
    const outputPass = new OutputPass();

    composer.addPass(renderPass);
    composer.addPass(bloomPass);
    composer.addPass(outputPass);

    composerRef.current = composer;

    return () => {
      renderPass.dispose();
      bloomPass.dispose();
      outputPass.dispose();
      composer.dispose();
      composerRef.current = null;
    };
  }, [camera, gl, resolutionScale, scene]);

  useEffect(() => {
    const composer = composerRef.current;
    if (!composer) return;
    composer.setPixelRatio(viewport.dpr);
    composer.setSize(size.width, size.height);
  }, [size.height, size.width, viewport.dpr]);

  useFrame(() => {
    composerRef.current?.render();
  }, 1);

  return null;
}

function DirectRenderRig() {
  const { gl, scene, camera } = useThree();
  useFrame(() => {
    gl.render(scene, camera);
  }, 1);
  return null;
}

interface NeuralBrainRigProps {
  anatomicalGeo: THREE.BufferGeometry;
  textures: AnatomicalVolumeTextures;
  network: ParsedNetworkPayload;
  tier: RenderQualityTier;
  isMobileLayout: boolean;
  isLandscapeMobile: boolean;
  isIntegratedGpu: boolean;
  isActive: boolean;
  freezePointer: boolean;
  pointerRef: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  onIntegratedDetected?: () => void;
  onTierDowngrade?: (nextTier: RenderQualityTier) => void;
  onTelemetry?: (telemetry: NeuralBrainTelemetry) => void;
  onSceneReady?: () => void;
}

function NeuralBrainRig({
  anatomicalGeo,
  textures,
  network,
  tier,
  isMobileLayout,
  isLandscapeMobile,
  isIntegratedGpu,
  isActive,
  freezePointer,
  pointerRef,
  onIntegratedDetected,
  onTierDowngrade,
  onTelemetry,
  onSceneReady,
}: NeuralBrainRigProps) {
  const { gl, scene, camera, size } = useThree();
  const profile = QUALITY_PROFILES[tier];
  const brainGroupRef = useRef<THREE.Group>(null);
  const currentsGroupRef = useRef<THREE.Group>(null);
  const auraMeshRef = useRef<THREE.Mesh>(null);
  const pointerWorldVec = useMemo(() => new THREE.Vector3(0, 0, 1.5), []);
  const smoothPointerRef = useRef({ x: 0, y: 0 });
  const warmupMsRef = useRef(0);
  const stableFramesRef = useRef(0);
  const firstFrameSentRef = useRef(false);
  const rendererLabelRef = useRef("WebGL");
  const perfRef = useRef({
    frames: 0,
    accumMs: 0,
    frameSamples: [] as number[],
    slowStreak: 0,
    lastTransitionAt: 0,
    lastEmitMs: 0,
  });

  // Materials
  const atmosphereMaterial = useMemo(() => createDeepAtmosphereMaterial(), []);
  const auraMaterial = useMemo(() => createCrimsonAuraMaterial(), []);
  const distantDustMaterial = useMemo(() => createAtmosphericDustMaterial(0.0, 0.85), []);
  const foregroundBokehMaterial = useMemo(() => createAtmosphericDustMaterial(0.78, 0.58), []);
  const anatomicalMaterial = useMemo(() => createAnatomicalVolumeMaterial(textures), [textures]);

  const primaryRibbonMat = useMemo(
    () => createOpticalRibbonMaterial({ alphaScale: 1.42, widthScale: 4.9, viewBiasZ: 0.026 }),
    [],
  );
  const branchRibbonMat = useMemo(
    () => createOpticalRibbonMaterial({ alphaScale: 1.24, widthScale: 3.7, viewBiasZ: 0.021 }),
    [],
  );
  const tertiaryLineMat = useMemo(() => createTertiaryMicrofiberMaterial(), []);
  const hubMaterial = useMemo(() => createInstancedSynapticHubMaterial(), []);
  const surfaceParticleMat = useMemo(() => createClusteredParticleMaterial(false), []);
  const interiorParticleMat = useMemo(() => createClusteredParticleMaterial(true), []);
  const streamRibbonMat = useMemo(
    () =>
      createOpticalRibbonMaterial({
        alphaScale: 1.12,
        widthScale: 5.4,
        viewBiasZ: 0.0,
        isDataStream: true,
      }),
    [],
  );
  const ambientStreamMat = useMemo(
    () =>
      createOpticalRibbonMaterial({
        alphaScale: 0.78,
        widthScale: 5.8,
        viewBiasZ: 0.0,
        isDataStream: true,
      }),
    [],
  );
  const midgroundPulseMat = useMemo(() => createMidgroundPulseMaterial(), []);
  const streamPacketMat = useMemo(() => createFlowingCurrentParticleMaterial(), []);

  useEffect(() => {
    gl.info.autoReset = false;
    const start = performance.now();
    try {
      gl.compile(scene, camera);
      const rawCtx = gl.getContext();
      const dbg = rawCtx.getExtension("WEBGL_debug_renderer_info");
      if (dbg) {
        const unmasked = rawCtx.getParameter(dbg.UNMASKED_RENDERER_WEBGL);
        const vendor = rawCtx.getParameter(dbg.UNMASKED_VENDOR_WEBGL);
        if (typeof unmasked === "string" && unmasked.length > 0) {
          rendererLabelRef.current =
            typeof vendor === "string" && vendor.length > 0 && !unmasked.includes(vendor)
              ? `${vendor} / ${unmasked}`
              : unmasked;
        }
      }
    } catch {
      // Ignore WebGL debug extension restriction cleanly
    }
    warmupMsRef.current = Number((performance.now() - start).toFixed(2));
    return () => {
      gl.info.autoReset = true;
    };
  }, [camera, gl, scene]);

  // Reset hysteresis accumulators across pause/resume or tier switches so inactive periods never trigger false downgrades
  useEffect(() => {
    const perf = perfRef.current;
    perf.frames = 0;
    perf.accumMs = 0;
    perf.frameSamples = [];
    perf.slowStreak = 0;
    perf.lastEmitMs = performance.now();
  }, [isActive, tier]);

  // Optical Fiber Ribbon Buffers
  const primaryRibbon = useMemo(
    () => buildBillboardRibbonGeometry([{ data: network.primarySegments, ratio: profile.primaryPathwayRatio }]),
    [network.primarySegments, profile.primaryPathwayRatio],
  );
  const secondaryAndSubRibbon = useMemo(
    () =>
      buildBillboardRibbonGeometry([
        { data: network.branchSegments, ratio: profile.secondaryPathwayRatio },
        { data: network.cerebStemSegments, ratio: profile.cerebStemRatio },
      ]),
    [network.branchSegments, network.cerebStemSegments, profile.cerebStemRatio, profile.secondaryPathwayRatio],
  );
  const tertiaryLines = useMemo(
    () => buildTertiaryLineGeometry(network.tertiarySegments, profile.tertiaryRatio),
    [network.tertiarySegments, profile.tertiaryRatio],
  );

  // Layer 3: 47 Instanced Synaptic Hubs (1 draw call)
  const { hubGeo, activeHubCount } = useMemo(() => {
    const total = Math.floor(network.hubs.length / 8);
    const count = Math.max(1, Math.min(total, Math.floor(total * profile.hubRatio)));
    const quad = new THREE.PlaneGeometry(2, 2);
    const inst = new THREE.InstancedBufferGeometry();
    if (quad.index) {
      inst.setIndex(quad.index);
    }
    const posAttr = quad.attributes.position;
    const uvAttr = quad.attributes.uv;
    if (posAttr) inst.setAttribute("position", posAttr);
    if (uvAttr) inst.setAttribute("uv", uvAttr);
    inst.instanceCount = count;

    const aHubPos = new Float32Array(count * 3);
    const aTier = new Float32Array(count);
    const aSeed = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      const b = i * 8;
      aHubPos[i * 3] = network.hubs[b]!;
      aHubPos[i * 3 + 1] = network.hubs[b + 1]!;
      aHubPos[i * 3 + 2] = network.hubs[b + 2]!;
      aTier[i] = network.hubs[b + 6]!;
      aSeed[i] = network.hubs[b + 7]!;
    }
    inst.setAttribute("aHubPos", new THREE.InstancedBufferAttribute(aHubPos, 3));
    inst.setAttribute("aTier", new THREE.InstancedBufferAttribute(aTier, 1));
    inst.setAttribute("aSeed", new THREE.InstancedBufferAttribute(aSeed, 1));
    quad.dispose();
    return { hubGeo: inst, activeHubCount: count };
  }, [network.hubs, profile.hubRatio]);

  // Layer 4 & 5: Split Clustered Particles cleanly into Surface/Stem Embers vs Deep Core Interior
  const { surfaceParticleGeo, interiorParticleGeo, activeSurfaceParticles, activeInteriorParticles } = useMemo(() => {
    const avail = Math.floor(network.particles.length / 6);
    const takeTotal = Math.min(avail, profile.particleCount + profile.interiorParticleCount);
    const surfList: number[] = [];
    const surfSize: number[] = [];
    const surfSeed: number[] = [];
    const surfStem: number[] = [];

    const intList: number[] = [];
    const intSize: number[] = [];
    const intSeed: number[] = [];
    const intStem: number[] = [];

    for (let i = 0; i < takeTotal; i++) {
      const b = i * 6;
      const x = network.particles[b]!;
      const y = network.particles[b + 1]!;
      const z = network.particles[b + 2]!;
      const sz = network.particles[b + 3]!;
      const sd = network.particles[b + 4]!;
      const st = network.particles[b + 5]!;
      // Approximate interior core particles (inside 0.72 ellipsoid radius & above stem)
      const rEll = Math.sqrt((x / 0.70) ** 2 + (y / 0.62) ** 2 + (z / 1.04) ** 2);
      if (st < 0.5 && rEll < 0.74 && intSize.length < profile.interiorParticleCount) {
        intList.push(x, y, z);
        intSize.push(sz);
        intSeed.push(sd);
        intStem.push(0);
      } else if (surfSize.length < profile.particleCount) {
        surfList.push(x, y, z);
        surfSize.push(sz);
        surfSeed.push(sd);
        surfStem.push(st);
      }
    }

    const mkGeo = (p: number[], s: number[], sd: number[], st: number[]) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(p), 3));
      g.setAttribute("aSize", new THREE.BufferAttribute(new Float32Array(s), 1));
      g.setAttribute("aSeed", new THREE.BufferAttribute(new Float32Array(sd), 1));
      g.setAttribute("aIsStem", new THREE.BufferAttribute(new Float32Array(st), 1));
      return g;
    };

    return {
      surfaceParticleGeo: mkGeo(surfList, surfSize, surfSeed, surfStem),
      interiorParticleGeo: mkGeo(intList, intSize, intSeed, intStem),
      activeSurfaceParticles: surfSize.length,
      activeInteriorParticles: intSize.length,
    };
  }, [network.particles, profile.interiorParticleCount, profile.particleCount]);

  // Layer 6: Sweeping Background Orbital Data Streams + Traveling Energy Packets
  const streamRibbon = useMemo(
    () => buildBillboardRibbonGeometry([{ data: network.streamSegments, ratio: profile.currentParticleRatio }]),
    [network.streamSegments, profile.currentParticleRatio],
  );
  const { streamPacketGeo, activeStreamPackets } = useMemo(() => {
    const avail = Math.floor(network.streamPackets.length / 10);
    const take = Math.max(0, Math.min(avail, Math.floor(avail * profile.currentParticleRatio)));
    const pos = new Float32Array(take * 3);
    const tan = new Float32Array(take * 3);
    const prog = new Float32Array(take);
    const spd = new Float32Array(take);
    const sd = new Float32Array(take);
    const sz = new Float32Array(take);
    for (let i = 0; i < take; i++) {
      const b = i * 10;
      pos[i * 3] = network.streamPackets[b]!;
      pos[i * 3 + 1] = network.streamPackets[b + 1]!;
      pos[i * 3 + 2] = network.streamPackets[b + 2]!;
      tan[i * 3] = network.streamPackets[b + 3]!;
      tan[i * 3 + 1] = network.streamPackets[b + 4]!;
      tan[i * 3 + 2] = network.streamPackets[b + 5]!;
      prog[i] = network.streamPackets[b + 6]!;
      spd[i] = network.streamPackets[b + 7]!;
      sd[i] = network.streamPackets[b + 8]!;
      sz[i] = network.streamPackets[b + 9]!;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("aTangent", new THREE.BufferAttribute(tan, 3));
    g.setAttribute("aProgress", new THREE.BufferAttribute(prog, 1));
    g.setAttribute("aSpeed", new THREE.BufferAttribute(spd, 1));
    g.setAttribute("aSeed", new THREE.BufferAttribute(sd, 1));
    g.setAttribute("aSize", new THREE.BufferAttribute(sz, 1));
    return { streamPacketGeo: g, activeStreamPackets: take };
  }, [network.streamPackets, profile.currentParticleRatio]);

  // Expanded Viewport Atmosphere: Distant Embers, Midground Curved Streams & Pulses, and Foreground Depth Bokeh
  const distantDustGeo = useMemo(
    () => buildDustField(profile.dustCount, 17.5, 10.5, -8.2, -0.8, 0.06, 0.18, 100),
    [profile.dustCount],
  );
  const ambientStream = useMemo(
    () => buildAmbientViewportStreams(profile.ambientStreamCount, isMobileLayout),
    [isMobileLayout, profile.ambientStreamCount],
  );
  const midgroundPulseGeo = useMemo(
    () => buildMidgroundPulses(profile.midgroundPulseCount, 4200),
    [profile.midgroundPulseCount],
  );
  const foregroundDustGeo = useMemo(
    () => buildDustField(profile.foregroundDustCount, 16.5, 9.5, 2.0, 4.2, 0.32, 0.56, 9100),
    [profile.foregroundDustCount],
  );

  useEffect(() => {
    return () => {
      primaryRibbon.geo.dispose();
      secondaryAndSubRibbon.geo.dispose();
      tertiaryLines.geo.dispose();
      hubGeo.dispose();
      surfaceParticleGeo.dispose();
      interiorParticleGeo.dispose();
      streamRibbon.geo.dispose();
      ambientStream.geo.dispose();
      midgroundPulseGeo.dispose();
      streamPacketGeo.dispose();
      distantDustGeo.dispose();
      foregroundDustGeo.dispose();
      atmosphereMaterial.dispose();
      auraMaterial.dispose();
      distantDustMaterial.dispose();
      foregroundBokehMaterial.dispose();
      anatomicalMaterial.dispose();
      primaryRibbonMat.dispose();
      branchRibbonMat.dispose();
      tertiaryLineMat.dispose();
      hubMaterial.dispose();
      surfaceParticleMat.dispose();
      interiorParticleMat.dispose();
      streamRibbonMat.dispose();
      ambientStreamMat.dispose();
      midgroundPulseMat.dispose();
      streamPacketMat.dispose();
    };
  }, [
    ambientStream.geo,
    ambientStreamMat,
    anatomicalMaterial,
    atmosphereMaterial,
    auraMaterial,
    branchRibbonMat,
    distantDustGeo,
    distantDustMaterial,
    foregroundBokehMaterial,
    foregroundDustGeo,
    hubGeo,
    hubMaterial,
    interiorParticleGeo,
    interiorParticleMat,
    midgroundPulseGeo,
    midgroundPulseMat,
    primaryRibbon.geo,
    primaryRibbonMat,
    secondaryAndSubRibbon.geo,
    streamPacketGeo,
    streamPacketMat,
    streamRibbon.geo,
    streamRibbonMat,
    surfaceParticleGeo,
    surfaceParticleMat,
    tertiaryLineMat,
    tertiaryLines.geo,
  ]);

  useFrame(() => {
    gl.info.reset();
  }, -1);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.1);
    const t = state.clock.elapsedTime;
    const dpr = gl.getPixelRatio();
    const aspect = size.width / Math.max(size.height, 1);

    // Ignore single resume spikes (> 250ms) from tab switches or offscreen scroll pauses
    if (isActive && delta <= 0.25) {
      const perf = perfRef.current;
      perf.frames += 1;
      perf.accumMs += delta * 1000;
      if (t > 2.5) {
        perf.frameSamples.push(delta * 1000);
        if (perf.frameSamples.length > 120) {
          perf.frameSamples.shift();
        }
      }
    }

    const ptr = pointerRef.current;
    const allowPtr = ptr.active && !isMobileLayout && !freezePointer;
    const targetPtrX = allowPtr ? ptr.x : 0;
    const targetPtrY = allowPtr ? ptr.y : 0;
    smoothPointerRef.current.x = THREE.MathUtils.damp(smoothPointerRef.current.x, targetPtrX, 3.2, dt);
    smoothPointerRef.current.y = THREE.MathUtils.damp(smoothPointerRef.current.y, targetPtrY, 3.2, dt);

    const isPortraitMobile = isMobileLayout && !isLandscapeMobile && aspect < 1.0;
    const camTargetZ = isPortraitMobile ? 6.95 : isLandscapeMobile ? 6.8 : 6.45;
    const fovRad = THREE.MathUtils.degToRad(42);
    const visibleHalfH = Math.tan(fovRad / 2) * camTargetZ;
    const visibleHalfW = visibleHalfH * aspect;

    // Gate R2.1 Anatomical Extents in Three.js units (~2.16 long, ~1.79 high)
    let brainTargetX = 0;
    let brainTargetY = 0.08;
    let brainTargetScale = 1.85;
    if (isLandscapeMobile) {
      brainTargetX = Math.min(2.8, Math.max(1.4, visibleHalfW * 0.44));
      brainTargetY = 0.06;
      brainTargetScale = Math.min(1.65, Math.max(1.08, (visibleHalfH * 2 * 0.72) / 1.79));
    } else if (isMobileLayout) {
      brainTargetX = isPortraitMobile ? 0.05 : 0;
      brainTargetY = isPortraitMobile
        ? size.height < 620
          ? -0.02
          : size.height >= 900
            ? -0.04
            : 0.01
        : 0.06;
      const targetWidthFraction = size.height < 620 ? 0.84 : aspect < 0.7 ? 0.93 : isPortraitMobile ? 0.76 : 0.45;
      const scaleFromWidth = (visibleHalfW * 2 * targetWidthFraction) / 2.16;
      const maxHeightFraction =
        size.height < 620 ? 0.30 : size.height < 680 ? 0.34 : isPortraitMobile ? 0.42 : 0.62;
      const scaleFromHeight = (visibleHalfH * 2 * maxHeightFraction) / 1.79;
      brainTargetScale = Math.min(scaleFromWidth, scaleFromHeight);
    } else {
      // Gate R2.1 Desktop Composition (right side framing, quiet left typography zone)
      const scaleFromH = (visibleHalfH * 2 * 0.74) / 1.79;
      const maxScaleW = (visibleHalfW * 0.56) / 1.12;
      brainTargetScale = THREE.MathUtils.clamp(Math.min(scaleFromH, maxScaleW), 1.38, 2.08);
      const maxSafeCenterX = visibleHalfW - 1.10 * brainTargetScale - 0.16;
      brainTargetX = Math.min(3.15, Math.min(maxSafeCenterX, Math.max(1.36, visibleHalfW * 0.42)));
      brainTargetY = 0.22;
    }

    const mobileFlag = isMobileLayout ? 1.0 : 0.0;
    const bloomFlag = profile.enableBloom ? 1.0 : 0.0;
    const portraitMaskFlag = isPortraitMobile ? 1.0 : 0.0;
    const mobileReveal = 1.0;

    // Layer 6 Deep Atmosphere
    atmosphereMaterial.uniforms.uTime.value = t;
    atmosphereMaterial.uniforms.uAspect.value = aspect;
    atmosphereMaterial.uniforms.uIsMobile.value = mobileFlag;
    atmosphereMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    atmosphereMaterial.uniforms.uBrainScreenUv.value.set(
      0.5 + brainTargetX / (visibleHalfW * 2),
      0.5 + brainTargetY / (visibleHalfH * 2),
    );
    atmosphereMaterial.uniforms.uPointerNdc.value.set(smoothPointerRef.current.x, smoothPointerRef.current.y);

    const spreadX = isPortraitMobile ? Math.max(0.85, aspect / 0.8) : Math.max(1.0, aspect / 1.15);
    distantDustMaterial.uniforms.uTime.value = t;
    distantDustMaterial.uniforms.uPixelRatio.value = dpr;
    distantDustMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    distantDustMaterial.uniforms.uParallax.value.set(-smoothPointerRef.current.x * 1.15, -smoothPointerRef.current.y * 0.70);
    distantDustMaterial.uniforms.uSpreadX.value = spreadX;

    foregroundBokehMaterial.uniforms.uTime.value = t;
    foregroundBokehMaterial.uniforms.uPixelRatio.value = dpr;
    foregroundBokehMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    foregroundBokehMaterial.uniforms.uParallax.value.set(-smoothPointerRef.current.x * 1.70, -smoothPointerRef.current.y * 1.05);
    foregroundBokehMaterial.uniforms.uSpreadX.value = spreadX;

    const exposure = profile.enableBloom ? 1.08 : 1.15;

    anatomicalMaterial.uniforms.uTime.value = t;
    anatomicalMaterial.uniforms.uIsMobile.value = mobileFlag;
    anatomicalMaterial.uniforms.uReveal.value = mobileReveal;

    primaryRibbonMat.uniforms.uTime.value = t;
    primaryRibbonMat.uniforms.uExposure.value = exposure;
    primaryRibbonMat.uniforms.uIsMobile.value = mobileFlag;
    primaryRibbonMat.uniforms.uHasBloom.value = bloomFlag;
    primaryRibbonMat.uniforms.uReveal.value = mobileReveal;

    branchRibbonMat.uniforms.uTime.value = t;
    branchRibbonMat.uniforms.uExposure.value = exposure * 0.95;
    branchRibbonMat.uniforms.uIsMobile.value = mobileFlag;
    branchRibbonMat.uniforms.uHasBloom.value = bloomFlag;
    branchRibbonMat.uniforms.uReveal.value = mobileReveal;

    tertiaryLineMat.uniforms.uTime.value = t;
    tertiaryLineMat.uniforms.uExposure.value = exposure;
    tertiaryLineMat.uniforms.uIsMobile.value = mobileFlag;
    tertiaryLineMat.uniforms.uReveal.value = mobileReveal;

    hubMaterial.uniforms.uTime.value = t;
    hubMaterial.uniforms.uExposure.value = exposure * 1.06;
    hubMaterial.uniforms.uIsMobile.value = mobileFlag;
    hubMaterial.uniforms.uHasBloom.value = bloomFlag;
    hubMaterial.uniforms.uReveal.value = mobileReveal;

    surfaceParticleMat.uniforms.uTime.value = t;
    surfaceParticleMat.uniforms.uPixelRatio.value = dpr;
    surfaceParticleMat.uniforms.uExposure.value = exposure;
    surfaceParticleMat.uniforms.uIsMobile.value = mobileFlag;
    surfaceParticleMat.uniforms.uReveal.value = mobileReveal;

    interiorParticleMat.uniforms.uTime.value = t;
    interiorParticleMat.uniforms.uPixelRatio.value = dpr;
    interiorParticleMat.uniforms.uExposure.value = exposure;
    interiorParticleMat.uniforms.uIsMobile.value = mobileFlag;
    interiorParticleMat.uniforms.uReveal.value = mobileReveal;

    streamRibbonMat.uniforms.uTime.value = t;
    streamRibbonMat.uniforms.uExposure.value = exposure * 0.96;
    streamRibbonMat.uniforms.uIsMobile.value = mobileFlag;
    streamRibbonMat.uniforms.uHasBloom.value = bloomFlag;
    streamRibbonMat.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    streamRibbonMat.uniforms.uReveal.value = mobileReveal;

    ambientStreamMat.uniforms.uTime.value = t;
    ambientStreamMat.uniforms.uExposure.value = exposure * 0.92;
    ambientStreamMat.uniforms.uIsMobile.value = mobileFlag;
    ambientStreamMat.uniforms.uHasBloom.value = bloomFlag;
    ambientStreamMat.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    ambientStreamMat.uniforms.uReveal.value = mobileReveal;

    midgroundPulseMat.uniforms.uTime.value = t;
    midgroundPulseMat.uniforms.uPixelRatio.value = dpr;
    midgroundPulseMat.uniforms.uExposure.value = exposure;
    midgroundPulseMat.uniforms.uBrainCenter.value.set(brainTargetX, brainTargetY, 0);
    midgroundPulseMat.uniforms.uSpreadX.value = spreadX;
    midgroundPulseMat.uniforms.uPointerNdc.value.set(smoothPointerRef.current.x, smoothPointerRef.current.y);
    midgroundPulseMat.uniforms.uIsMobile.value = mobileFlag;
    midgroundPulseMat.uniforms.uIsPortraitMask.value = portraitMaskFlag;

    streamPacketMat.uniforms.uTime.value = t;
    streamPacketMat.uniforms.uPixelRatio.value = dpr;
    streamPacketMat.uniforms.uExposure.value = exposure * 1.05;
    streamPacketMat.uniforms.uIsMobile.value = mobileFlag;
    streamPacketMat.uniforms.uIsPortraitMask.value = portraitMaskFlag;

    auraMaterial.uniforms.uIsMobile.value = mobileFlag;

    pointerWorldVec.set(smoothPointerRef.current.x * 1.5, smoothPointerRef.current.y * 1.2, 1.45);
    const targetStrength = ptr.active && !isMobileLayout && !freezePointer ? 1.0 : 0.0;
    const dampedStrength = THREE.MathUtils.damp(hubMaterial.uniforms.uPointerStrength.value, targetStrength, 4.5, dt);

    for (const mat of [anatomicalMaterial, primaryRibbonMat, branchRibbonMat, hubMaterial, surfaceParticleMat, interiorParticleMat]) {
      mat.uniforms.uPointerWorld.value.lerp(pointerWorldVec, 0.14);
      mat.uniforms.uPointerStrength.value = dampedStrength;
    }
    ambientStreamMat.uniforms.uPointerWorld.value.set(
      smoothPointerRef.current.x * visibleHalfW,
      smoothPointerRef.current.y * visibleHalfH,
      0.2,
    );
    ambientStreamMat.uniforms.uPointerStrength.value = dampedStrength;

    const baseYaw = (network.meta.heroCameraAlign.targetYawRad ?? -1.177) + Math.sin(t * 0.24) * 0.072;
    const basePitch = -0.045 + Math.cos(t * 0.20) * 0.020;
    const ptrYaw = isMobileLayout ? 0 : smoothPointerRef.current.x * 0.095;
    const ptrPitch = isMobileLayout ? 0 : -smoothPointerRef.current.y * 0.055;

    if (brainGroupRef.current) {
      brainGroupRef.current.position.x = THREE.MathUtils.damp(brainGroupRef.current.position.x, brainTargetX, 5, dt);
      brainGroupRef.current.position.y = THREE.MathUtils.damp(
        brainGroupRef.current.position.y,
        brainTargetY + Math.sin(t * 0.42) * 0.022,
        5,
        dt,
      );
      brainGroupRef.current.scale.setScalar(
        THREE.MathUtils.damp(brainGroupRef.current.scale.x, brainTargetScale, 5, dt),
      );
      brainGroupRef.current.rotation.y = THREE.MathUtils.damp(brainGroupRef.current.rotation.y, baseYaw + ptrYaw, 3.2, dt);
      brainGroupRef.current.rotation.x = THREE.MathUtils.damp(brainGroupRef.current.rotation.x, basePitch + ptrPitch, 3.2, dt);
    }

    if (currentsGroupRef.current) {
      currentsGroupRef.current.position.x = THREE.MathUtils.damp(currentsGroupRef.current.position.x, brainTargetX, 4.5, dt);
      currentsGroupRef.current.position.y = THREE.MathUtils.damp(currentsGroupRef.current.position.y, brainTargetY, 4.5, dt);
      currentsGroupRef.current.rotation.y = THREE.MathUtils.damp(currentsGroupRef.current.rotation.y, baseYaw + ptrYaw * 0.65, 3.0, dt);
      currentsGroupRef.current.rotation.x = THREE.MathUtils.damp(currentsGroupRef.current.rotation.x, basePitch + ptrPitch * 0.5, 3.0, dt);
      const streamS = brainTargetScale * (isPortraitMobile ? 1.05 : 1.14);
      currentsGroupRef.current.scale.set(streamS, brainTargetScale * 1.04, streamS * (aspect > 1.85 ? 1.28 : 1.12));
    }

    if (auraMeshRef.current) {
      auraMeshRef.current.position.x = brainTargetX;
      auraMeshRef.current.position.y = brainTargetY;
      auraMeshRef.current.scale.setScalar(isMobileLayout ? 3.2 * brainTargetScale : 3.7 * brainTargetScale);
      auraMeshRef.current.quaternion.copy(camera.quaternion);
    }

    const camTargetX = isMobileLayout ? 0 : smoothPointerRef.current.x * 0.12;
    const camTargetY = isMobileLayout ? 0 : smoothPointerRef.current.y * 0.08;
    camera.position.x = THREE.MathUtils.damp(camera.position.x, camTargetX, 3.2, dt);
    camera.position.y = THREE.MathUtils.damp(camera.position.y, camTargetY, 3.2, dt);
    camera.position.z = THREE.MathUtils.damp(camera.position.z, camTargetZ, 3.2, dt);
    camera.lookAt(0, 0, 0);
  });

  useFrame((state) => {
    if (!firstFrameSentRef.current) {
      stableFramesRef.current += 1;
      if (stableFramesRef.current >= 2) {
        firstFrameSentRef.current = true;
        onSceneReady?.();
      }
    }

    const perf = perfRef.current;
    const nowMs = performance.now();
    if (nowMs - perf.lastEmitMs < 1000 || perf.frames <= 0) {
      return;
    }

    const avgMs = perf.accumMs / perf.frames;
    const sorted = [...perf.frameSamples].sort((a, b) => a - b);
    const p50 = sorted.length > 0 ? (sorted[Math.floor(sorted.length * 0.5)] ?? avgMs) : avgMs;
    const p95 = sorted.length > 0 ? (sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] ?? avgMs) : avgMs;
    const fps = Math.round(1000 / Math.max(avgMs, 1));
    const dpr = gl.getPixelRatio();

    const payload: NeuralBrainTelemetry = {
      fps,
      avgFrameMs: Number(avgMs.toFixed(2)),
      p50FrameMs: Number(p50.toFixed(2)),
      p95FrameMs: Number(p95.toFixed(2)),
      particleCount: activeSurfaceParticles + activeInteriorParticles + activeHubCount + activeStreamPackets + profile.dustCount + profile.midgroundPulseCount + profile.foregroundDustCount,
      pathwayCount: primaryRibbon.segmentCount + secondaryAndSubRibbon.segmentCount + tertiaryLines.segmentCount + streamRibbon.segmentCount + ambientStream.segmentCount,
      tier,
      dpr: Number(dpr.toFixed(2)),
      framebufferWidth: Math.round(size.width * dpr),
      framebufferHeight: Math.round(size.height * dpr),
      drawCalls: gl.info.render.calls,
      triangles: gl.info.render.triangles,
      lines: gl.info.render.lines,
      points: gl.info.render.points,
      warmupMs: warmupMsRef.current,
      renderer: rendererLabelRef.current,
    };

    if (typeof window !== "undefined") {
      (window as Window & { __DATRONIX_PERF__?: NeuralBrainTelemetry }).__DATRONIX_PERF__ = payload;
    }
    onTelemetry?.(payload);

    // Hysteresis optimization/downgrade if sustained low frame rate
    const t = state.clock.elapsedTime;
    const cooldownPassed = nowMs - perf.lastTransitionAt > 4000;
    if (t > 3.0 && !isMobileLayout && tier === "high" && !isIntegratedGpu && avgMs > 22) {
      perf.slowStreak += 1;
      if (perf.slowStreak >= 2) {
        perf.slowStreak = 0;
        perf.lastTransitionAt = nowMs;
        onIntegratedDetected?.();
      }
    } else if (t > 4.0 && cooldownPassed && tier === "high" && avgMs > 38) {
      perf.slowStreak += 1;
      if (perf.slowStreak >= 3) {
        perf.slowStreak = 0;
        perf.lastTransitionAt = nowMs;
        onTierDowngrade?.("balanced");
      }
    } else if (t > 4.0 && cooldownPassed && tier === "balanced" && avgMs > 54) {
      perf.slowStreak += 1;
      if (perf.slowStreak >= 3) {
        perf.slowStreak = 0;
        perf.lastTransitionAt = nowMs;
        onTierDowngrade?.("mobile");
      }
    } else if (t > 4.0 && cooldownPassed && tier === "mobile-high" && avgMs > 34) {
      perf.slowStreak += 1;
      if (perf.slowStreak >= 3) {
        perf.slowStreak = 0;
        perf.lastTransitionAt = nowMs;
        onTierDowngrade?.("mobile");
      }
    } else {
      perf.slowStreak = 0;
    }

    perf.frames = 0;
    perf.accumMs = 0;
    perf.lastEmitMs = nowMs;
  }, 2);

  return (
    <>
      <color attach="background" args={["#0D0809"]} />
      <fog attach="fog" args={["#0D0809", 9.5, 22.0]} />

      {/* Layer 6: Deep Crimson-Burgundy Atmospheric Backdrop */}
      <mesh renderOrder={-50} frustumCulled={false}>
        <planeGeometry args={[2, 2]} />
        <primitive object={atmosphereMaterial} attach="material" />
      </mesh>

      <mesh ref={auraMeshRef} position={[isMobileLayout ? 0 : 1.8, 0.08, -1.7]} renderOrder={-25}>
        <planeGeometry args={[1, 1]} />
        <primitive object={auraMaterial} attach="material" />
      </mesh>

      {/* Layer 6: Distant Ambient Embers */}
      {profile.dustCount > 0 ? (
        <points geometry={distantDustGeo} material={distantDustMaterial} renderOrder={-20} />
      ) : null}

      {/* Layer 6 Expanded: Full-Viewport Curved Energy Streams & Midground Traveling Pulses */}
      {ambientStream.segmentCount > 0 ? (
        <mesh geometry={ambientStream.geo} material={ambientStreamMat} frustumCulled={false} renderOrder={-18} />
      ) : null}
      {profile.midgroundPulseCount > 0 ? (
        <points geometry={midgroundPulseGeo} material={midgroundPulseMat} frustumCulled={false} renderOrder={-17} />
      ) : null}

      {/* Layer 6: Orbital Background Data Ribbons & Traveling Energy Packets */}
      <group ref={currentsGroupRef} position={[isMobileLayout ? 0.06 : 1.8, 0.08, 0]}>
        <mesh geometry={streamRibbon.geo} material={streamRibbonMat} renderOrder={5} />
        {activeStreamPackets > 0 ? (
          <points geometry={streamPacketGeo} material={streamPacketMat} renderOrder={5} />
        ) : null}
      </group>

      {/* Layers 1–5: Gate R2.1 Hybrid Neural Intelligence Core */}
      <group
        ref={brainGroupRef}
        position={[isLandscapeMobile ? 1.7 : isMobileLayout ? 0.06 : 1.8, 0.08, 0]}
        rotation={[network.meta.heroCameraAlign.targetPitchRad ?? 0.065, network.meta.heroCameraAlign.targetYawRad ?? -1.177, 0]}
        scale={isMobileLayout ? 1.05 : 1.85}
      >
        {/* Render Interior Corona Radiata Dust BEFORE Layer 1 Translucent Obsidian-Burgundy Volume */}
        {activeInteriorParticles > 0 ? (
          <points geometry={interiorParticleGeo} material={interiorParticleMat} renderOrder={-14} />
        ) : null}

        {/* Layer 1: Decimated Anatomical Sculpt + Baked 4-Map Surface Atlas */}
        <mesh geometry={anatomicalGeo} material={anatomicalMaterial} renderOrder={-12} />

        {/* Layer 2: Hair-Thin Cortical Tertiary Silk Weave */}
        {tertiaryLines.segmentCount > 0 ? (
          <lineSegments geometry={tertiaryLines.geo} material={tertiaryLineMat} renderOrder={1} />
        ) : null}

        {/* Layer 2 & 5: Primary Geodesic Optical Pathways + Secondary Branches + Cerebellar/Brainstem Tracts */}
        <mesh geometry={primaryRibbon.geo} material={primaryRibbonMat} renderOrder={2} />
        <mesh geometry={secondaryAndSubRibbon.geo} material={branchRibbonMat} renderOrder={2} />

        {/* Layer 4: Clustered Gold/Amber/Champagne Cortical & Stem Embers */}
        <points geometry={surfaceParticleGeo} material={surfaceParticleMat} renderOrder={3} />

        {/* Layer 3: 47 Instanced Tiered Synaptic Hubs */}
        <mesh geometry={hubGeo} material={hubMaterial} frustumCulled={false} renderOrder={4} />
      </group>

      {/* Layer 6: Foreground Bokeh */}
      <points geometry={foregroundDustGeo} material={foregroundBokehMaterial} renderOrder={6} />

      {profile.enableBloom ? (
        <SelectiveBloomRig
          resolutionScale={isIntegratedGpu && tier === "high" ? 0.42 : profile.bloomResolutionScale}
        />
      ) : (
        <DirectRenderRig />
      )}
    </>
  );
}

export default function NeuralBrainScene({
  tier,
  isMobileLayout,
  isLandscapeMobile,
  isActive,
  freezePointer = false,
  pointerRef,
  onTierDowngrade,
  onTelemetry,
  onSceneReady,
  onContextLost,
  onContextRestored,
}: NeuralBrainSceneProps) {
  const [anatomicalGeo, setAnatomicalGeo] = useState<THREE.BufferGeometry | null>(null);
  const [textures, setTextures] = useState<AnatomicalVolumeTextures | null>(null);
  const [network, setNetwork] = useState<ParsedNetworkPayload | null>(null);
  const [isIntegratedGpu, setIsIntegratedGpu] = useState<boolean>(() =>
    typeof window !== "undefined" && !isMobileLayout
      ? isIntegratedDesktopGpu(getWebGLRendererHint())
      : false,
  );
  const [adaptiveDpr, setAdaptiveDpr] = useState<number>(() =>
    typeof window !== "undefined"
      ? computeAdaptiveDpr(
          tier,
          window.innerWidth,
          window.innerHeight,
          window.devicePixelRatio || 1,
          !isMobileLayout && isIntegratedDesktopGpu(getWebGLRendererHint()),
        )
      : 1,
  );

  useEffect(() => {
    if (typeof document === "undefined") return;
    if (!isMobileLayout && isIntegratedGpu) {
      document.documentElement.setAttribute("data-gpu-tier", "integrated");
    } else {
      document.documentElement.setAttribute("data-gpu-tier", "discrete");
    }
    return () => {
      document.documentElement.removeAttribute("data-gpu-tier");
    };
  }, [isIntegratedGpu, isMobileLayout]);

  useEffect(() => {
    const updateBudgetDpr = () => {
      setAdaptiveDpr(
        computeAdaptiveDpr(
          tier,
          window.innerWidth,
          window.innerHeight,
          window.devicePixelRatio || 1,
          !isMobileLayout && isIntegratedGpu,
        ),
      );
    };
    updateBudgetDpr();
    window.addEventListener("resize", updateBudgetDpr);
    return () => window.removeEventListener("resize", updateBudgetDpr);
  }, [isIntegratedGpu, isMobileLayout, tier]);

  // Load Shared 4-Map Baked Atlas + Packed Neural Network Binary Once
  useEffect(() => {
    let cancelled = false;
    const texLoader = new THREE.TextureLoader();

    const loadTex = (url: string) =>
      new Promise<THREE.Texture>((resolve, reject) => {
        texLoader.load(
          url,
          (t) => {
            t.flipY = false;
            t.colorSpace = THREE.NoColorSpace;
            t.wrapS = THREE.ClampToEdgeWrapping;
            t.wrapT = THREE.ClampToEdgeWrapping;
            t.minFilter = THREE.LinearMipmapLinearFilter;
            t.magFilter = THREE.LinearFilter;
            t.needsUpdate = true;
            resolve(t);
          },
          undefined,
          reject,
        );
      });

    async function loadSharedAssets() {
      const [normalMap, curvatureMap, aoMap, thicknessMap, metaRes, binRes] = await Promise.all([
        loadTex("/assets/brain/brain-normal.webp"),
        loadTex("/assets/brain/brain-curvature.webp"),
        loadTex("/assets/brain/brain-ao.webp"),
        loadTex("/assets/brain/brain-thickness.webp"),
        fetch("/assets/brain/neural-network-r3.meta.json"),
        fetch("/assets/brain/neural-network-r3.bin"),
      ]);

      if (!metaRes.ok || !binRes.ok) {
        throw new Error(`Failed loading Gate R3 neural buffers (${metaRes.status}/${binRes.status})`);
      }

      const meta = (await metaRes.json()) as NetworkMeta;
      const buf = await binRes.arrayBuffer();

      const sliceF32 = (s: SectionSlice) => new Float32Array(buf, s.byteOffset, s.byteLength / 4);
      const parsed: ParsedNetworkPayload = {
        meta,
        primarySegments: sliceF32(meta.sections.primarySegments),
        branchSegments: sliceF32(meta.sections.branchSegments),
        cerebStemSegments: sliceF32(meta.sections.cerebStemSegments),
        tertiarySegments: sliceF32(meta.sections.tertiarySegments),
        streamSegments: sliceF32(meta.sections.streamSegments),
        streamPackets: sliceF32(meta.sections.streamPackets),
        hubs: sliceF32(meta.sections.hubs),
        particles: sliceF32(meta.sections.particles),
      };

      if (!cancelled) {
        setTextures({ normalMap, curvatureMap, aoMap, thicknessMap });
        setNetwork(parsed);
      } else {
        normalMap.dispose();
        curvatureMap.dispose();
        aoMap.dispose();
        thicknessMap.dispose();
      }
    }

    loadSharedAssets().catch((err) => {
      console.error("Gate R3 asset load error:", err);
    });

    return () => {
      cancelled = true;
    };
  }, []);

  // Load LOD-matched Draco GLB Geometry
  useEffect(() => {
    if (tier === "fallback") return;
    let cancelled = false;
    const glbUrl = QUALITY_PROFILES[tier].glbUrl;
    const draco = new DRACOLoader();
    draco.setDecoderPath("/draco/");
    const loader = new GLTFLoader();
    loader.setDRACOLoader(draco);

    loader.load(
      glbUrl,
      (gltf) => {
        let foundGeo: THREE.BufferGeometry | null = null;
        gltf.scene.traverse((child) => {
          if (!foundGeo && child instanceof THREE.Mesh && child.geometry) {
            foundGeo = child.geometry.clone();
          }
        });
        if (foundGeo) {
          const geo = foundGeo as THREE.BufferGeometry;
          if (!geo.attributes.tangent) {
            geo.computeTangents();
          }
          if (!cancelled) {
            setAnatomicalGeo((prev) => {
              prev?.dispose();
              return geo;
            });
          } else {
            geo.dispose();
          }
        }
        draco.dispose();
      },
      undefined,
      (err) => {
        console.error("Gate R3 GLB load error:", err);
        draco.dispose();
      },
    );

    return () => {
      cancelled = true;
    };
  }, [tier]);

  if (!anatomicalGeo || !textures || !network) {
    return null;
  }

  return (
    <Canvas
      dpr={adaptiveDpr}
      camera={{
        position: [0, 0, sceneManifest.heroComposition.desktop.cameraThree.position[2] ?? 6.45],
        fov: sceneManifest.heroComposition.desktop.cameraThree.verticalFovDeg,
        near: 0.1,
        far: 34,
      }}
      frameloop={isActive ? "always" : "demand"}
      onCreated={({ gl }) => {
        const el = gl.domElement;
        try {
          const rawCtx = gl.getContext();
          const dbg = rawCtx.getExtension("WEBGL_debug_renderer_info");
          if (dbg) {
            const unmasked = rawCtx.getParameter(dbg.UNMASKED_RENDERER_WEBGL);
            if (typeof unmasked === "string" && !isMobileLayout && isIntegratedDesktopGpu(unmasked)) {
              setIsIntegratedGpu(true);
            }
          }
        } catch {
          // Ignore masked renderer extension
        }
        const handleLost = (e: Event) => {
          e.preventDefault();
          onContextLost?.();
        };
        const handleRestored = () => {
          onContextRestored?.();
        };
        el.addEventListener("webglcontextlost", handleLost);
        el.addEventListener("webglcontextrestored", handleRestored);
      }}
      gl={{
        antialias: true,
        powerPreference: "high-performance",
        alpha: false,
        toneMapping: THREE.ACESFilmicToneMapping,
        toneMappingExposure: sceneManifest.lighting.exposure,
      }}
      className="h-full w-full"
    >
      <NeuralBrainRig
        anatomicalGeo={anatomicalGeo}
        textures={textures}
        network={network}
        tier={tier}
        isMobileLayout={isMobileLayout}
        isLandscapeMobile={isLandscapeMobile}
        isIntegratedGpu={!isMobileLayout && isIntegratedGpu}
        isActive={isActive}
        freezePointer={freezePointer}
        pointerRef={pointerRef}
        onIntegratedDetected={() => {
          if (!isMobileLayout) setIsIntegratedGpu(true);
        }}
        onTierDowngrade={onTierDowngrade}
        onTelemetry={onTelemetry}
        onSceneReady={onSceneReady}
      />
    </Canvas>
  );
}
