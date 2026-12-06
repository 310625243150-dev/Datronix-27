"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import {
  createAtmosphericDustMaterial,
  createCorticalParticleMaterial,
  createCorticalShellMaterial,
  createCrimsonAuraMaterial,
  createDeepAtmosphereMaterial,
  createFlowingCurrentParticleMaterial,
  createFlowingCurrentThreadMaterial,
  createPathwayImpulseMaterial,
  createSynapticHubMaterial,
  createVolumetricCoreParticleMaterial,
} from "@/components/cinematic/brainShaders";
import {
  computeAdaptiveDpr,
  QUALITY_PROFILES,
  type RenderQualityTier,
} from "@/lib/quality-tiers";
import sceneManifest from "../../../cinematic/scene-manifest.json";

interface BrainV3Payload {
  vertexCount: number;
  hubCount: number;
  primarySegments: number;
  secondarySegments: number;
  interiorLineSegments?: number;
  interiorParticleCount?: number;
  ribbonCount?: number;
  ribbonStrandCount?: number;
  ribbonPointsPerStrand?: number;
  currentParticleCount: number;
  positions: number[];
  normals: number[];
  sulc: number[];
  hubPositions: number[];
  hubNormals: number[];
  hubSeeds: number[];
  primaryPositions: number[];
  primaryMeta: number[];
  secondaryPositions: number[];
  secondaryMeta: number[];
  interiorLinePositions?: number[];
  interiorLineMeta?: number[];
  interiorParticlePos?: number[];
  interiorParticleMeta?: number[];
  currentParticlePos: number[];
  currentParticleTan: number[];
  currentParticleMeta: number[];
}

interface BrainShellPayload {
  faces: number[];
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
  pointerRef: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  onTierDowngrade?: (nextTier: RenderQualityTier) => void;
  onTelemetry?: (telemetry: NeuralBrainTelemetry) => void;
}

function seeded(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

function SelectiveBloomRig() {
  const { gl, scene, camera, size } = useThree();
  const composerRef = useRef<EffectComposer | null>(null);
  const bloomPassRef = useRef<UnrealBloomPass | null>(null);

  useEffect(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.toneMappingExposure = sceneManifest.lighting.exposure;

    const composer = new EffectComposer(gl);
    const renderPass = new RenderPass(scene, camera);
    const bloomPass = new UnrealBloomPass(
      new THREE.Vector2(size.width, size.height),
      sceneManifest.lighting.bloom.strength,
      sceneManifest.lighting.bloom.radius,
      sceneManifest.lighting.bloom.threshold,
    );
    const outputPass = new OutputPass();

    composer.addPass(renderPass);
    composer.addPass(bloomPass);
    composer.addPass(outputPass);

    composerRef.current = composer;
    bloomPassRef.current = bloomPass;

    return () => {
      composer.dispose();
      composerRef.current = null;
      bloomPassRef.current = null;
    };
  }, [camera, gl, scene, size.height, size.width]);

  useEffect(() => {
    if (composerRef.current) {
      composerRef.current.setSize(size.width, size.height);
    }
    if (bloomPassRef.current) {
      bloomPassRef.current.setSize(size.width, size.height);
    }
  }, [size.width, size.height]);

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

function buildLineBuffer(
  srcPositions: number[],
  srcMeta: number[],
  totalSegments: number,
  ratio: number,
): { geo: THREE.BufferGeometry; count: number } {
  if (ratio <= 0 || totalSegments <= 0) {
    const emptyGeo = new THREE.BufferGeometry();
    emptyGeo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(0), 3));
    emptyGeo.setAttribute("aProgress", new THREE.BufferAttribute(new Float32Array(0), 1));
    emptyGeo.setAttribute("aSeed", new THREE.BufferAttribute(new Float32Array(0), 1));
    emptyGeo.setAttribute("aIsBridge", new THREE.BufferAttribute(new Float32Array(0), 1));
    return { geo: emptyGeo, count: 0 };
  }

  const segCount = Math.max(1, Math.floor(totalSegments * ratio));
  const posArr = new Float32Array(segCount * 6);
  const progArr = new Float32Array(segCount * 2);
  const seedArr = new Float32Array(segCount * 2);
  const bridgeArr = new Float32Array(segCount * 2);

  for (let s = 0; s < segCount; s++) {
    const p6 = s * 6;
    for (let k = 0; k < 6; k++) {
      posArr[p6 + k] = srcPositions[p6 + k] ?? 0;
    }
    const m4 = s * 4;
    const d2 = s * 2;
    progArr[d2] = srcMeta[m4] ?? 0;
    progArr[d2 + 1] = srcMeta[m4 + 1] ?? 1;
    const seed = srcMeta[m4 + 2] ?? 0.5;
    const bridge = srcMeta[m4 + 3] ?? 0;
    seedArr[d2] = seed;
    seedArr[d2 + 1] = seed;
    bridgeArr[d2] = bridge;
    bridgeArr[d2 + 1] = bridge;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));
  geo.setAttribute("aProgress", new THREE.BufferAttribute(progArr, 1));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seedArr, 1));
  geo.setAttribute("aIsBridge", new THREE.BufferAttribute(bridgeArr, 1));

  return { geo, count: segCount };
}

function buildDustField(
  count: number,
  zMin: number,
  zMax: number,
  parallaxMin: number,
  parallaxMax: number,
  seedOffset: number,
): THREE.BufferGeometry {
  const pos = new Float32Array(count * 3);
  const seed = new Float32Array(count);
  const tint = new Float32Array(count);
  const depth = new Float32Array(count);

  for (let i = 0; i < count; i++) {
    const i3 = i * 3;
    const r1 = seeded(i * 5 + 1 + seedOffset);
    const r2 = seeded(i * 5 + 2 + seedOffset);
    const r3 = seeded(i * 5 + 3 + seedOffset);
    pos[i3] = (r1 - 0.5) * 14.0;
    pos[i3 + 1] = (r2 - 0.5) * 9.0;
    pos[i3 + 2] = zMin + r3 * (zMax - zMin);
    seed[i] = r1;
    tint[i] = r2 > 0.72 ? 1 : 0;
    depth[i] = parallaxMin + r3 * (parallaxMax - parallaxMin);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
  geo.setAttribute("aTint", new THREE.BufferAttribute(tint, 1));
  geo.setAttribute("aDepth", new THREE.BufferAttribute(depth, 1));
  return geo;
}

interface NeuralBrainRigProps {
  asset: BrainV3Payload;
  shell: BrainShellPayload | null;
  tier: RenderQualityTier;
  isMobileLayout: boolean;
  isLandscapeMobile: boolean;
  pointerRef: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  onTierDowngrade?: (nextTier: RenderQualityTier) => void;
  onTelemetry?: (telemetry: NeuralBrainTelemetry) => void;
}

function NeuralBrainRig({
  asset,
  shell,
  tier,
  isMobileLayout,
  isLandscapeMobile,
  pointerRef,
  onTierDowngrade,
  onTelemetry,
}: NeuralBrainRigProps) {
  const { gl, scene, camera, size } = useThree();
  const profile = QUALITY_PROFILES[tier];
  const isPortraitRender = isMobileLayout && !isLandscapeMobile;
  const brainGroupRef = useRef<THREE.Group>(null);
  const currentsGroupRef = useRef<THREE.Group>(null);
  const auraMeshRef = useRef<THREE.Mesh>(null);
  const pointerWorldVec = useMemo(() => new THREE.Vector3(0, 0, 1.5), []);
  const smoothPointerRef = useRef({ x: 0, y: 0 });
  const warmupMsRef = useRef(0);
  const rendererLabelRef = useRef("WebGL");
  const perfRef = useRef({
    frames: 0,
    accumMs: 0,
    frameSamples: [] as number[],
    slowStreak: 0,
    lastTransitionAt: 0,
    lastEmitMs: 0,
  });

  // 6-Layer Coordinated Hybrid Neural Intelligence Materials
  const atmosphereMaterial = useMemo(() => createDeepAtmosphereMaterial(), []);
  const distantDustMaterial = useMemo(() => createAtmosphericDustMaterial(0.0, 0.9), []);
  const foregroundBokehMaterial = useMemo(() => createAtmosphericDustMaterial(0.75, 0.65), []);
  const volumetricCoreMaterial = useMemo(() => createVolumetricCoreParticleMaterial(), []);
  const particleMaterial = useMemo(() => createCorticalParticleMaterial(), []);
  const hubMaterial = useMemo(() => createSynapticHubMaterial(), []);
  const primaryPathwayMat = useMemo(() => createPathwayImpulseMaterial(1.0), []);
  const secondaryPathwayMat = useMemo(() => createPathwayImpulseMaterial(0.55), []);
  const interiorPathwayMat = useMemo(() => createPathwayImpulseMaterial(0.68), []);
  const currentMaterial = useMemo(() => createFlowingCurrentParticleMaterial(), []);
  const currentThreadMaterial = useMemo(() => createFlowingCurrentThreadMaterial(), []);
  const shellMaterial = useMemo(() => createCorticalShellMaterial(), []);
  const auraMaterial = useMemo(() => createCrimsonAuraMaterial(), []);

  // Precompile shaders asynchronously once geometry mounts, detect GPU renderer, and disable autoReset for full-pass telemetry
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
      // Ignore WebGL debug extension errors cleanly
    }
    warmupMsRef.current = Number((performance.now() - start).toFixed(2));
    return () => {
      gl.info.autoReset = true;
    };
  }, [camera, gl, scene]);

  // Layer 4 Supporting Cortical Sparks
  const { particleGeo, activeParticleCount } = useMemo(() => {
    const stride = profile.particleStride;
    const indices: number[] = [];
    for (let i = 0; i < asset.vertexCount; i += stride) {
      indices.push(i);
    }

    const total = indices.length;
    const positions = new Float32Array(total * 3);
    const normals = new Float32Array(total * 3);
    const sulc = new Float32Array(total);
    const seeds = new Float32Array(total);
    const layers = new Float32Array(total);

    for (let ptr = 0; ptr < total; ptr++) {
      const i = indices[ptr] ?? 0;
      const s3 = i * 3;
      const d3 = ptr * 3;
      positions[d3] = asset.positions[s3] ?? 0;
      positions[d3 + 1] = asset.positions[s3 + 1] ?? 0;
      positions[d3 + 2] = asset.positions[s3 + 2] ?? 0;
      normals[d3] = asset.normals[s3] ?? 0;
      normals[d3 + 1] = asset.normals[s3 + 1] ?? 1;
      normals[d3 + 2] = asset.normals[s3 + 2] ?? 0;
      sulc[ptr] = asset.sulc[i] ?? 0.5;
      seeds[ptr] = seeded(i + 17);
      layers[ptr] = seeded(i * 3 + 7);
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geo.setAttribute("aNormal", new THREE.BufferAttribute(normals, 3));
    geo.setAttribute("aSulc", new THREE.BufferAttribute(sulc, 1));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 1));
    geo.setAttribute("aLayer", new THREE.BufferAttribute(layers, 1));
    return { particleGeo: geo, activeParticleCount: total };
  }, [asset, profile.particleStride]);

  // Layer 4 Champagne-Gold Synaptic Hubs
  const { hubGeo, activeHubCount } = useMemo(() => {
    const count = Math.max(1, Math.floor(asset.hubCount * profile.hubRatio));
    const step = asset.hubCount / count;
    const pos = new Float32Array(count * 3);
    const norm = new Float32Array(count * 3);
    const seeds = new Float32Array(count);

    for (let h = 0; h < count; h++) {
      const src = Math.min(asset.hubCount - 1, Math.floor(h * step));
      const s3 = src * 3;
      const d3 = h * 3;
      pos[d3] = asset.hubPositions[s3] ?? 0;
      pos[d3 + 1] = asset.hubPositions[s3 + 1] ?? 0;
      pos[d3 + 2] = asset.hubPositions[s3 + 2] ?? 0;
      norm[d3] = asset.hubNormals[s3] ?? 0;
      norm[d3 + 1] = asset.hubNormals[s3 + 1] ?? 1;
      norm[d3 + 2] = asset.hubNormals[s3 + 2] ?? 0;
      seeds[h] = asset.hubSeeds[src] ?? 0.5;
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("aNormal", new THREE.BufferAttribute(norm, 3));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 1));
    return { hubGeo: geo, activeHubCount: count };
  }, [asset, profile.hubRatio]);

  // Layer 4 Primary & Secondary Curved Filaments
  const primaryPaths = useMemo(
    () =>
      buildLineBuffer(
        asset.primaryPositions,
        asset.primaryMeta,
        asset.primarySegments,
        profile.primaryPathwayRatio,
      ),
    [asset.primaryMeta, asset.primaryPositions, asset.primarySegments, profile.primaryPathwayRatio],
  );

  const secondaryPaths = useMemo(
    () =>
      buildLineBuffer(
        asset.secondaryPositions,
        asset.secondaryMeta,
        asset.secondarySegments,
        profile.secondaryPathwayRatio,
      ),
    [asset.secondaryMeta, asset.secondaryPositions, asset.secondarySegments, profile.secondaryPathwayRatio],
  );

  // Layer 2 Volumetric Interior Data Core Particles
  const { interiorGeo, activeInteriorCount } = useMemo(() => {
    const srcPos = asset.interiorParticlePos ?? [];
    const srcMeta = asset.interiorParticleMeta ?? [];
    const totalSrc = asset.interiorParticleCount ?? Math.floor(srcPos.length / 3);
    const count = Math.max(0, Math.floor(totalSrc * profile.interiorParticleRatio));
    if (count === 0) {
      const empty = new THREE.BufferGeometry();
      empty.setAttribute("position", new THREE.BufferAttribute(new Float32Array(0), 3));
      empty.setAttribute("aDepthWeight", new THREE.BufferAttribute(new Float32Array(0), 1));
      empty.setAttribute("aSeed", new THREE.BufferAttribute(new Float32Array(0), 1));
      empty.setAttribute("aSize", new THREE.BufferAttribute(new Float32Array(0), 1));
      return { interiorGeo: empty, activeInteriorCount: 0 };
    }

    const step = totalSrc / count;
    const pos = new Float32Array(count * 3);
    const depthWeight = new Float32Array(count);
    const seed = new Float32Array(count);
    const sz = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      const src = Math.min(totalSrc - 1, Math.floor(i * step));
      const s3 = src * 3;
      const d3 = i * 3;
      pos[d3] = srcPos[s3] ?? 0;
      pos[d3 + 1] = srcPos[s3 + 1] ?? 0;
      pos[d3 + 2] = srcPos[s3 + 2] ?? 0;
      depthWeight[i] = srcMeta[s3] ?? 0.5;
      seed[i] = srcMeta[s3 + 1] ?? 0.5;
      sz[i] = srcMeta[s3 + 2] ?? 1.0;
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("aDepthWeight", new THREE.BufferAttribute(depthWeight, 1));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
    geo.setAttribute("aSize", new THREE.BufferAttribute(sz, 1));
    return { interiorGeo: geo, activeInteriorCount: count };
  }, [asset, profile.interiorParticleRatio]);

  // Layer 1 & 4 Interior Thalamic/Core Optical Filaments (rendered before depth-only shell)
  const interiorPaths = useMemo(
    () =>
      buildLineBuffer(
        asset.interiorLinePositions ?? [],
        asset.interiorLineMeta ?? [],
        asset.interiorLineSegments ?? 0,
        profile.interiorParticleRatio,
      ),
    [asset.interiorLineMeta, asset.interiorLinePositions, asset.interiorLineSegments, profile.interiorParticleRatio],
  );

  // Layer 3 & 5 Multi-Strand Flowing Data Ribbons
  const { currentGeo, activeCurrentCount } = useMemo(() => {
    const count = Math.max(
      1,
      Math.floor(asset.currentParticleCount * profile.currentParticleRatio),
    );
    const step = asset.currentParticleCount / count;
    const pos = new Float32Array(count * 3);
    const tan = new Float32Array(count * 3);
    const prog = new Float32Array(count);
    const speed = new Float32Array(count);
    const seed = new Float32Array(count);
    const size = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      const src = Math.min(asset.currentParticleCount - 1, Math.floor(i * step));
      const s3 = src * 3;
      const d3 = i * 3;
      pos[d3] = asset.currentParticlePos[s3] ?? 0;
      pos[d3 + 1] = asset.currentParticlePos[s3 + 1] ?? 0;
      pos[d3 + 2] = asset.currentParticlePos[s3 + 2] ?? 0;
      tan[d3] = asset.currentParticleTan[s3] ?? 0;
      tan[d3 + 1] = asset.currentParticleTan[s3 + 1] ?? 1;
      tan[d3 + 2] = asset.currentParticleTan[s3 + 2] ?? 0;

      const m4 = src * 4;
      prog[i] = asset.currentParticleMeta[m4] ?? 0;
      speed[i] = asset.currentParticleMeta[m4 + 1] ?? 0.25;
      seed[i] = asset.currentParticleMeta[m4 + 2] ?? 0.5;
      size[i] = asset.currentParticleMeta[m4 + 3] ?? 1.0;
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("aTangent", new THREE.BufferAttribute(tan, 3));
    geo.setAttribute("aProgress", new THREE.BufferAttribute(prog, 1));
    geo.setAttribute("aSpeed", new THREE.BufferAttribute(speed, 1));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
    geo.setAttribute("aSize", new THREE.BufferAttribute(size, 1));

    return { currentGeo: geo, activeCurrentCount: count };
  }, [asset, profile.currentParticleRatio]);

  // Multi-strand flowing data ribbon splines built from ribbon strand samples
  const currentThreadGeo = useMemo(() => {
    const ptsPerStream = asset.ribbonPointsPerStrand ?? 56;
    const totalStreams = Math.floor(asset.currentParticleCount / ptsPerStream);
    const activeStreams = Math.max(1, Math.floor(totalStreams * profile.currentParticleRatio));
    const segsPerStream = ptsPerStream - 1;
    const totalSegs = activeStreams * segsPerStream;

    const pos = new Float32Array(totalSegs * 6);
    const prog = new Float32Array(totalSegs * 2);
    const seed = new Float32Array(totalSegs * 2);
    const weight = new Float32Array(totalSegs * 2);

    let outSeg = 0;
    for (let s = 0; s < activeStreams; s++) {
      const streamStart = s * ptsPerStream;
      const streamSeed = seeded(s * 97 + 5);
      const strandInRibbon = s % 3; // 0, 1 (center core), 2
      const strandWeight = strandInRibbon === 1 ? 1.15 : 0.72;
      for (let p = 0; p < segsPerStream; p++) {
        const aIdx = (streamStart + p) * 3;
        const bIdx = (streamStart + p + 1) * 3;
        const p6 = outSeg * 6;
        pos[p6] = asset.currentParticlePos[aIdx] ?? 0;
        pos[p6 + 1] = asset.currentParticlePos[aIdx + 1] ?? 0;
        pos[p6 + 2] = asset.currentParticlePos[aIdx + 2] ?? 0;
        pos[p6 + 3] = asset.currentParticlePos[bIdx] ?? 0;
        pos[p6 + 4] = asset.currentParticlePos[bIdx + 1] ?? 0;
        pos[p6 + 5] = asset.currentParticlePos[bIdx + 2] ?? 0;

        const d2 = outSeg * 2;
        prog[d2] = p / segsPerStream;
        prog[d2 + 1] = (p + 1) / segsPerStream;
        seed[d2] = streamSeed;
        seed[d2 + 1] = streamSeed;
        weight[d2] = strandWeight;
        weight[d2 + 1] = strandWeight;
        outSeg += 1;
      }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("aProgress", new THREE.BufferAttribute(prog, 1));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seed, 1));
    geo.setAttribute("aWeight", new THREE.BufferAttribute(weight, 1));
    return geo;
  }, [asset, profile.currentParticleRatio]);

  // Invisible Depth-Only Cortical Occluder (colorWrite: false, zero biological tissue)
  const shellGeo = useMemo(() => {
    if (!shell || !profile.enableCorticalShell) return null;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute(
      "position",
      new THREE.BufferAttribute(new Float32Array(asset.positions), 3),
    );
    geo.setIndex(shell.faces);
    return geo;
  }, [asset.positions, profile.enableCorticalShell, shell]);

  // Layer 2 Distant Screen-Wide Data Particles
  const distantDustGeo = useMemo(
    () => buildDustField(profile.dustCount, -7.5, -0.5, 0.04, 0.14, 100),
    [profile.dustCount],
  );

  // Layer 5 Foreground Depth Bokeh Particles
  const foregroundDustCount = tier === "high" ? 95 : tier === "balanced" ? 55 : 28;
  const foregroundDustGeo = useMemo(
    () => buildDustField(foregroundDustCount, 2.2, 4.3, 0.25, 0.45, 9100),
    [foregroundDustCount],
  );

  useEffect(() => {
    return () => {
      particleGeo.dispose();
      interiorGeo.dispose();
      interiorPaths.geo.dispose();
      hubGeo.dispose();
      primaryPaths.geo.dispose();
      secondaryPaths.geo.dispose();
      currentGeo.dispose();
      currentThreadGeo.dispose();
      shellGeo?.dispose();
      distantDustGeo.dispose();
      foregroundDustGeo.dispose();
      atmosphereMaterial.dispose();
      distantDustMaterial.dispose();
      foregroundBokehMaterial.dispose();
      volumetricCoreMaterial.dispose();
      particleMaterial.dispose();
      hubMaterial.dispose();
      primaryPathwayMat.dispose();
      secondaryPathwayMat.dispose();
      interiorPathwayMat.dispose();
      currentMaterial.dispose();
      currentThreadMaterial.dispose();
      shellMaterial.dispose();
      auraMaterial.dispose();
    };
  }, [
    atmosphereMaterial,
    auraMaterial,
    currentGeo,
    currentMaterial,
    currentThreadGeo,
    currentThreadMaterial,
    distantDustGeo,
    distantDustMaterial,
    foregroundBokehMaterial,
    foregroundDustGeo,
    hubGeo,
    hubMaterial,
    interiorGeo,
    interiorPathwayMat,
    interiorPaths.geo,
    particleGeo,
    particleMaterial,
    primaryPathwayMat,
    primaryPaths.geo,
    secondaryPathwayMat,
    secondaryPaths.geo,
    shellGeo,
    shellMaterial,
    volumetricCoreMaterial,
  ]);

  // Reset draw-call counters before scene render (priority 0) & post-processing (priority 1)
  useFrame(() => {
    gl.info.reset();
  }, -1);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.1);
    const t = state.clock.elapsedTime;
    const dpr = gl.getPixelRatio();
    const aspect = size.width / Math.max(size.height, 1);

    const perf = perfRef.current;
    perf.frames += 1;
    perf.accumMs += delta * 1000;
    if (t > 2.5) {
      perf.frameSamples.push(delta * 1000);
      if (perf.frameSamples.length > 120) {
        perf.frameSamples.shift();
      }
    }

    // Smooth pointer coordinates for multi-layer parallax
    const ptr = pointerRef.current;
    const targetPtrX = ptr.active && !isMobileLayout ? ptr.x : 0;
    const targetPtrY = ptr.active && !isMobileLayout ? ptr.y : 0;
    smoothPointerRef.current.x = THREE.MathUtils.damp(
      smoothPointerRef.current.x,
      targetPtrX,
      3.2,
      dt,
    );
    smoothPointerRef.current.y = THREE.MathUtils.damp(
      smoothPointerRef.current.y,
      targetPtrY,
      3.2,
      dt,
    );

    const isPortraitMobile = isMobileLayout && !isLandscapeMobile && aspect < 1.0;
    const camTargetZ = isPortraitMobile ? 6.95 : isLandscapeMobile ? 6.8 : 6.45;
    const fovRad = THREE.MathUtils.degToRad(42);
    const visibleHalfH = Math.tan(fovRad / 2) * camTargetZ;
    const visibleHalfW = visibleHalfH * aspect;

    let brainTargetX = 0;
    let brainTargetY = 0.02;
    let brainTargetScale = 1.0;
    if (isLandscapeMobile) {
      // Dedicated right-side framing for compact landscape phones
      brainTargetX = Math.min(2.85, Math.max(1.45, visibleHalfW * 0.43));
      brainTargetY = -0.02;
      brainTargetScale = Math.min(0.95, Math.max(0.68, (visibleHalfH * 2 * 0.64) / 2.85));
    } else if (isMobileLayout) {
      // Gate A1.2 Portrait Immersive Poster framing: perspective-compensated ~82-84% width + centered hemispheres
      brainTargetX = isPortraitMobile ? 0.11 : 0;
      brainTargetY = isPortraitMobile
        ? size.height < 620
          ? -visibleHalfH * 0.042
          : -visibleHalfH * 0.015
        : 0.0;
      const targetWidthFraction = aspect < 0.7 ? 0.84 : isPortraitMobile ? 0.74 : 0.44;
      const scaleFromWidth = (visibleHalfW * 2 * targetWidthFraction) / 3.85;
      const maxHeightFraction =
        size.height < 620 ? 0.275 : size.height < 680 ? 0.31 : isPortraitMobile ? 0.38 : 0.62;
      const scaleFromHeight = (visibleHalfH * 2 * maxHeightFraction) / 2.7;
      brainTargetScale = Math.min(scaleFromWidth, scaleFromHeight);
    } else {
      // Preserved Gate A1 Desktop composition with safe right-edge margin guard for 1024x768 & square displays
      const baseScale = THREE.MathUtils.clamp(
        visibleHalfW * 0.245,
        aspect < 1.55 ? 0.80 : 0.96,
        1.18,
      );
      const maxScaleFit = (visibleHalfW * 0.56) / 1.92;
      brainTargetScale = Math.min(baseScale, maxScaleFit);
      const maxSafeCenterX = visibleHalfW - 1.92 * brainTargetScale - 0.16;
      brainTargetX = Math.min(
        3.15,
        Math.min(maxSafeCenterX, Math.max(1.36, visibleHalfW * 0.42)),
      );
      brainTargetY = 0.02;
    }

    const mobileFlag = isMobileLayout ? 1.0 : 0.0;
    const portraitMaskFlag = isPortraitMobile ? 1.0 : 0.0;
    const mobileReveal = isMobileLayout
      ? THREE.MathUtils.clamp((t - 0.35) / 0.95, 0.38, 1.0)
      : 1.0;

    // Update Layer 6 Deep Atmosphere
    atmosphereMaterial.uniforms.uTime.value = t;
    atmosphereMaterial.uniforms.uAspect.value = aspect;
    atmosphereMaterial.uniforms.uIsMobile.value = mobileFlag;
    atmosphereMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    atmosphereMaterial.uniforms.uBrainScreenUv.value.set(
      0.5 + brainTargetX / (visibleHalfW * 2),
      0.5 + brainTargetY / (visibleHalfH * 2),
    );
    atmosphereMaterial.uniforms.uPointerNdc.value.set(
      smoothPointerRef.current.x,
      smoothPointerRef.current.y,
    );

    // Update Distant Data Dust & Foreground Bokeh Parallax
    const spreadX = isPortraitMobile ? Math.max(0.75, aspect / 0.9) : Math.max(1.0, aspect / 1.45);
    distantDustMaterial.uniforms.uTime.value = t;
    distantDustMaterial.uniforms.uPixelRatio.value = dpr;
    distantDustMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    distantDustMaterial.uniforms.uParallax.value.set(
      -smoothPointerRef.current.x * 0.9,
      -smoothPointerRef.current.y * 0.55,
    );
    distantDustMaterial.uniforms.uSpreadX.value = spreadX;

    foregroundBokehMaterial.uniforms.uTime.value = t;
    foregroundBokehMaterial.uniforms.uPixelRatio.value = dpr;
    foregroundBokehMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;
    foregroundBokehMaterial.uniforms.uParallax.value.set(
      -smoothPointerRef.current.x * 1.4,
      -smoothPointerRef.current.y * 0.85,
    );
    foregroundBokehMaterial.uniforms.uSpreadX.value = spreadX;

    // Final calibrated luminance & emission parity (rich metallic gold desktop + subtle interior depth + soft mobile)
    const particleExposure = profile.enableBloom ? 1.12 : isMobileLayout ? 1.48 : 1.28;
    const pathwayExposure = profile.enableBloom ? 1.08 : isMobileLayout ? 1.45 : 1.24;

    volumetricCoreMaterial.uniforms.uTime.value = t;
    volumetricCoreMaterial.uniforms.uPixelRatio.value = dpr;
    volumetricCoreMaterial.uniforms.uExposure.value = particleExposure;
    volumetricCoreMaterial.uniforms.uReveal.value = mobileReveal;
    volumetricCoreMaterial.uniforms.uIsMobile.value = mobileFlag;

    particleMaterial.uniforms.uTime.value = t;
    particleMaterial.uniforms.uPixelRatio.value = dpr;
    particleMaterial.uniforms.uBaseSize.value = isMobileLayout ? 6.8 : 4.2;
    particleMaterial.uniforms.uExposure.value = particleExposure;
    particleMaterial.uniforms.uIsMobile.value = mobileFlag;
    particleMaterial.uniforms.uReveal.value = mobileReveal;

    hubMaterial.uniforms.uTime.value = t;
    hubMaterial.uniforms.uPixelRatio.value = dpr;
    hubMaterial.uniforms.uBaseSize.value = isMobileLayout ? 22.5 : 16.5;
    hubMaterial.uniforms.uExposure.value = particleExposure;
    hubMaterial.uniforms.uIsMobile.value = mobileFlag;
    hubMaterial.uniforms.uReveal.value = mobileReveal;

    auraMaterial.uniforms.uIsMobile.value = mobileFlag;

    primaryPathwayMat.uniforms.uTime.value = t;
    primaryPathwayMat.uniforms.uExposure.value = pathwayExposure;
    primaryPathwayMat.uniforms.uReveal.value = mobileReveal;
    primaryPathwayMat.uniforms.uIsMobile.value = mobileFlag;

    secondaryPathwayMat.uniforms.uTime.value = t;
    secondaryPathwayMat.uniforms.uExposure.value = pathwayExposure;
    secondaryPathwayMat.uniforms.uReveal.value = mobileReveal;
    secondaryPathwayMat.uniforms.uIsMobile.value = mobileFlag;

    interiorPathwayMat.uniforms.uTime.value = t;
    interiorPathwayMat.uniforms.uExposure.value = pathwayExposure * 1.06;
    interiorPathwayMat.uniforms.uReveal.value = mobileReveal;
    interiorPathwayMat.uniforms.uIsMobile.value = mobileFlag;

    currentMaterial.uniforms.uTime.value = t;
    currentMaterial.uniforms.uPixelRatio.value = dpr;
    currentMaterial.uniforms.uExposure.value = pathwayExposure;
    currentMaterial.uniforms.uIsMobile.value = mobileFlag;
    currentMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;

    currentThreadMaterial.uniforms.uTime.value = t;
    currentThreadMaterial.uniforms.uExposure.value = pathwayExposure;
    currentThreadMaterial.uniforms.uIsMobile.value = mobileFlag;
    currentThreadMaterial.uniforms.uIsPortraitMask.value = portraitMaskFlag;

    pointerWorldVec.set(
      smoothPointerRef.current.x * 1.45,
      smoothPointerRef.current.y * 1.25,
      1.35,
    );
    particleMaterial.uniforms.uPointerWorld.value.lerp(pointerWorldVec, 0.12);
    hubMaterial.uniforms.uPointerWorld.value.copy(particleMaterial.uniforms.uPointerWorld.value);
    primaryPathwayMat.uniforms.uPointerWorld.value.copy(particleMaterial.uniforms.uPointerWorld.value);
    secondaryPathwayMat.uniforms.uPointerWorld.value.copy(particleMaterial.uniforms.uPointerWorld.value);
    interiorPathwayMat.uniforms.uPointerWorld.value.copy(particleMaterial.uniforms.uPointerWorld.value);

    const targetStrength = ptr.active && !isMobileLayout ? 1.0 : 0.0;
    const dampedStrength = THREE.MathUtils.damp(
      particleMaterial.uniforms.uPointerStrength.value,
      targetStrength,
      4.5,
      dt,
    );
    particleMaterial.uniforms.uPointerStrength.value = dampedStrength;
    hubMaterial.uniforms.uPointerStrength.value = dampedStrength;
    primaryPathwayMat.uniforms.uPointerStrength.value = dampedStrength;
    secondaryPathwayMat.uniforms.uPointerStrength.value = dampedStrength;
    interiorPathwayMat.uniforms.uPointerStrength.value = dampedStrength;

    if (brainGroupRef.current) {
      brainGroupRef.current.position.x = THREE.MathUtils.damp(
        brainGroupRef.current.position.x,
        brainTargetX,
        5,
        dt,
      );
      brainGroupRef.current.position.y = THREE.MathUtils.damp(
        brainGroupRef.current.position.y,
        brainTargetY + Math.sin(t * 0.42) * 0.024,
        5,
        dt,
      );
      brainGroupRef.current.scale.setScalar(
        THREE.MathUtils.damp(brainGroupRef.current.scale.x, brainTargetScale, 5, dt),
      );

      const baseYaw = -0.86 + Math.sin(t * 0.13) * 0.10;
      const basePitch = 0.14 + Math.cos(t * 0.11) * 0.025;
      const pointerYaw = isMobileLayout ? 0 : smoothPointerRef.current.x * 0.10;
      const pointerPitch = isMobileLayout ? 0 : -smoothPointerRef.current.y * 0.06;

      brainGroupRef.current.rotation.y = THREE.MathUtils.damp(
        brainGroupRef.current.rotation.y,
        baseYaw + pointerYaw,
        3.0,
        dt,
      );
      brainGroupRef.current.rotation.x = THREE.MathUtils.damp(
        brainGroupRef.current.rotation.x,
        basePitch + pointerPitch,
        3.0,
        dt,
      );
    }

    // Center multi-strand ribbons cleanly across landscape/desktop or diagonally through portrait poster
    if (currentsGroupRef.current) {
      currentsGroupRef.current.position.x = THREE.MathUtils.damp(
        currentsGroupRef.current.position.x,
        isPortraitMobile ? 0 : brainTargetX * 0.52,
        4,
        dt,
      );
      currentsGroupRef.current.position.y = THREE.MathUtils.damp(
        currentsGroupRef.current.position.y,
        brainTargetY,
        4,
        dt,
      );
      currentsGroupRef.current.rotation.z = THREE.MathUtils.damp(
        currentsGroupRef.current.rotation.z,
        isPortraitMobile ? 0.36 : 0,
        4,
        dt,
      );
      currentsGroupRef.current.scale.set(
        isPortraitMobile ? 0.58 : isLandscapeMobile ? 0.95 : Math.max(1.0, aspect / 1.55),
        isPortraitMobile ? 1.32 : isLandscapeMobile ? 0.88 : 1.05,
        1.0,
      );
    }

    if (auraMeshRef.current) {
      auraMeshRef.current.position.x = brainTargetX;
      auraMeshRef.current.position.y = brainTargetY;
      auraMeshRef.current.scale.setScalar(isMobileLayout ? 5.6 * brainTargetScale : 6.8 * brainTargetScale);
      auraMeshRef.current.quaternion.copy(camera.quaternion);
    }

    const camTargetX = isMobileLayout ? 0 : smoothPointerRef.current.x * 0.13;
    const camTargetY = isMobileLayout ? 0 : smoothPointerRef.current.y * 0.08;
    camera.position.x = THREE.MathUtils.damp(camera.position.x, camTargetX, 3.2, dt);
    camera.position.y = THREE.MathUtils.damp(camera.position.y, camTargetY, 3.2, dt);
    camera.position.z = THREE.MathUtils.damp(camera.position.z, camTargetZ, 3.2, dt);
    camera.lookAt(0, 0, 0);
  });

  // Post-render telemetry pass (priority 2): runs AFTER scene auto-render (0) and SelectiveBloomRig (1)
  useFrame((state) => {
    const perf = perfRef.current;
    const nowMs = performance.now();
    if (nowMs - perf.lastEmitMs < 1000 || perf.frames <= 0) {
      return;
    }

    const totalNodes =
      activeParticleCount +
      activeInteriorCount +
      activeHubCount +
      activeCurrentCount +
      profile.dustCount +
      foregroundDustCount;
    const totalPathways = primaryPaths.count + secondaryPaths.count + interiorPaths.count;

    const avgMs = perf.accumMs / perf.frames;
    const sorted = [...perf.frameSamples].sort((a, b) => a - b);
    const p50 =
      sorted.length > 0 ? (sorted[Math.floor(sorted.length * 0.5)] ?? avgMs) : avgMs;
    const p95 =
      sorted.length > 0
        ? (sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] ?? avgMs)
        : avgMs;
    const fps = Math.round(1000 / Math.max(avgMs, 1));
    const dpr = gl.getPixelRatio();

    const payload: NeuralBrainTelemetry = {
      fps,
      avgFrameMs: Number(avgMs.toFixed(2)),
      p50FrameMs: Number(p50.toFixed(2)),
      p95FrameMs: Number(p95.toFixed(2)),
      particleCount: totalNodes,
      pathwayCount: totalPathways,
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
      (window as Window & { __DATRONIX_PERF__?: NeuralBrainTelemetry }).__DATRONIX_PERF__ =
        payload;
    }
    onTelemetry?.(payload);

    // Hysteresis adaptation: require 3 consecutive slow windows after warmup + cooldown
    const t = state.clock.elapsedTime;
    const cooldownPassed = nowMs - perf.lastTransitionAt > 4000;
    if (t > 4.0 && cooldownPassed && tier === "high" && avgMs > 38) {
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
      <fog attach="fog" args={["#0D0809", 9.0, 21.0]} />

      {/* Layer 1: Full-Screen Evolving Deep Crimson & Obsidian Atmosphere */}
      <mesh renderOrder={-50} frustumCulled={false}>
        <planeGeometry args={[2, 2]} />
        <primitive object={atmosphereMaterial} attach="material" />
      </mesh>

      {/* Brain Atmospheric Crimson Halo */}
      <mesh
        ref={auraMeshRef}
        position={[isMobileLayout ? 0 : 1.8, isMobileLayout ? -0.05 : 0.02, -1.7]}
        renderOrder={-20}
      >
        <planeGeometry args={[1, 1]} />
        <primitive object={auraMaterial} attach="material" />
      </mesh>

      {/* Layer 2: Distant Screen-Wide Data Particles */}
      {profile.dustCount > 0 ? (
        <points geometry={distantDustGeo} material={distantDustMaterial} renderOrder={-5} />
      ) : null}

      {/* Layer 3: Wide Flowing Fibre-Optic Currents Across Peripheral Viewport */}
      <group ref={currentsGroupRef}>
        <lineSegments geometry={currentThreadGeo} material={currentThreadMaterial} renderOrder={2} />
        <points geometry={currentGeo} material={currentMaterial} renderOrder={3} />
      </group>

      {/* Layer 4 & 1-3: Central Light-Constructed Hybrid Neural Intelligence */}
      <group
        ref={brainGroupRef}
        position={[isLandscapeMobile ? 1.7 : isPortraitRender ? 0.11 : 1.8, isMobileLayout ? -0.04 : 0.02, 0]}
        rotation={[0.14, -0.86, 0]}
        scale={isPortraitRender ? 0.52 : isLandscapeMobile ? 0.78 : 1.0}
      >
        {/* Render Volumetric Core BEFORE Depth-Only Shell so internal particles & optical tracts glow through */}
        {activeInteriorCount > 0 ? (
          <points geometry={interiorGeo} material={volumetricCoreMaterial} renderOrder={-15} />
        ) : null}
        {interiorPaths.count > 0 ? (
          <lineSegments geometry={interiorPaths.geo} material={interiorPathwayMat} renderOrder={-14} />
        ) : null}

        {shellGeo ? (
          <mesh geometry={shellGeo} material={shellMaterial} scale={0.84} renderOrder={-10} />
        ) : null}

        <points geometry={particleGeo} material={particleMaterial} renderOrder={1} />
        <lineSegments geometry={primaryPaths.geo} material={primaryPathwayMat} renderOrder={2} />
        <lineSegments geometry={secondaryPaths.geo} material={secondaryPathwayMat} renderOrder={2} />
        <points geometry={hubGeo} material={hubMaterial} renderOrder={4} />
      </group>

      {/* Layer 5: Foreground Depth Bokeh Particles */}
      <points
        geometry={foregroundDustGeo}
        material={foregroundBokehMaterial}
        renderOrder={6}
      />

      {profile.enableBloom ? <SelectiveBloomRig /> : <DirectRenderRig />}
    </>
  );
}

export default function NeuralBrainScene({
  tier,
  isMobileLayout,
  isLandscapeMobile,
  isActive,
  pointerRef,
  onTierDowngrade,
  onTelemetry,
}: NeuralBrainSceneProps) {
  const [asset, setAsset] = useState<BrainV3Payload | null>(null);
  const [shell, setShell] = useState<BrainShellPayload | null>(null);
  const [adaptiveDpr, setAdaptiveDpr] = useState<number>(1);

  useEffect(() => {
    const updateBudgetDpr = () => {
      const next = computeAdaptiveDpr(
        tier,
        window.innerWidth,
        window.innerHeight,
        window.devicePixelRatio || 1,
      );
      setAdaptiveDpr(next);
    };
    updateBudgetDpr();
    window.addEventListener("resize", updateBudgetDpr);
    return () => window.removeEventListener("resize", updateBudgetDpr);
  }, [tier]);

  useEffect(() => {
    let cancelled = false;

    async function loadBrainAssets() {
      const [mainRes, shellRes] = await Promise.all([
        fetch("/assets/brain/neural-brain-procedural-v1.json"),
        fetch("/assets/brain/neural-brain-procedural-shell-v1.json"),
      ]);

      if (!mainRes.ok) {
        throw new Error(`Failed to fetch procedural neural brain asset: ${mainRes.status}`);
      }

      const mainJson = (await mainRes.json()) as BrainV3Payload;
      const shellJson = shellRes.ok
        ? ((await shellRes.json()) as BrainShellPayload)
        : null;

      if (!cancelled) {
        setAsset(mainJson);
        setShell(shellJson);
      }
    }

    loadBrainAssets().catch((err) => {
      console.error("Neural brain v3 asset load error:", err);
    });

    return () => {
      cancelled = true;
    };
  }, []);

  if (!asset) {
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
        asset={asset}
        shell={shell}
        tier={tier}
        isMobileLayout={isMobileLayout}
        isLandscapeMobile={isLandscapeMobile}
        pointerRef={pointerRef}
        onTierDowngrade={onTierDowngrade}
        onTelemetry={onTelemetry}
      />
    </Canvas>
  );
}
