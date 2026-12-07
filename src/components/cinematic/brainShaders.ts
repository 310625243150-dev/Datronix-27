import * as THREE from "three";

const GLSL_SAFE_MATH = /* glsl */ `
  float safePow(float b, float e) {
    return pow(max(b, 1e-5), e);
  }
  vec3 safeNormalize(vec3 v, vec3 fallbackDir) {
    float len = length(v);
    return len > 1e-5 ? (v / len) : fallbackDir;
  }
`;

export interface AnatomicalVolumeTextures {
  normalMap: THREE.Texture;
  curvatureMap: THREE.Texture;
  aoMap: THREE.Texture;
  thicknessMap: THREE.Texture;
}

export type AnatomicalVolumeShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uNormalMap: THREE.IUniform<THREE.Texture>;
    uCurvatureMap: THREE.IUniform<THREE.Texture>;
    uAoMap: THREE.IUniform<THREE.Texture>;
    uThicknessMap: THREE.IUniform<THREE.Texture>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

/**
 * Layer 1 — Anatomical Volume Shader
 * Obsidian (#0D0809) sulcal basins + Deep Burgundy (#241015) glass core,
 * driven by baked 2048px tangent normal + CorticalSulc curvature + AO + thickness.
 * Uses double-ended brainstem alpha fade so no truncated cylindrical lid shows inside temporal lobe.
 */
export function createAnatomicalVolumeMaterial(
  textures: AnatomicalVolumeTextures,
): AnatomicalVolumeShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: true,
    depthTest: true,
    polygonOffset: true,
    polygonOffsetFactor: 3,
    polygonOffsetUnits: 3,
    side: THREE.FrontSide,
    uniforms: {
      uTime: { value: 0 },
      uNormalMap: { value: textures.normalMap },
      uCurvatureMap: { value: textures.curvatureMap },
      uAoMap: { value: textures.aoMap },
      uThicknessMap: { value: textures.thicknessMap },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      attribute vec4 color;
      attribute vec4 tangent;

      uniform float uTime;

      varying vec2 vUv;
      varying vec3 vViewPos;
      varying vec3 vWorldPos;
      varying vec3 vNormalView;
      varying vec3 vTangentView;
      varying vec3 vBitangentView;
      varying vec4 vPartColor;

      void main() {
        vUv = uv;
        vPartColor = color;

        vec4 worldPos = modelMatrix * vec4(position, 1.0);
        vWorldPos = worldPos.xyz;
        vec4 mvPos = viewMatrix * worldPos;
        vViewPos = -mvPos.xyz;

        vec3 nView = safeNormalize(normalMatrix * normal, vec3(0.0, 0.0, 1.0));
        vec3 rawT = normalMatrix * tangent.xyz;
        vec3 orthoT = rawT - nView * dot(nView, rawT);
        vec3 fallbackAxis = abs(nView.z) < 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
        vec3 fallbackT = safeNormalize(cross(fallbackAxis, nView), vec3(1.0, 0.0, 0.0));
        vec3 tView = safeNormalize(orthoT, fallbackT);
        vec3 bView = cross(nView, tView) * (abs(tangent.w) > 0.5 ? tangent.w : 1.0);

        vNormalView = nView;
        vTangentView = tView;
        vBitangentView = bView;

        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uTime;
      uniform sampler2D uNormalMap;
      uniform sampler2D uCurvatureMap;
      uniform sampler2D uAoMap;
      uniform sampler2D uThicknessMap;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;
      uniform float uIsMobile;
      uniform float uReveal;

      varying vec2 vUv;
      varying vec3 vViewPos;
      varying vec3 vWorldPos;
      varying vec3 vNormalView;
      varying vec3 vTangentView;
      varying vec3 vBitangentView;
      varying vec4 vPartColor;

      void main() {
        vec3 mapN = texture2D(uNormalMap, vUv).xyz * 2.0 - 1.0;
        mapN.xy *= 0.65;
        vec3 N = safeNormalize(vTangentView * mapN.x + vBitangentView * mapN.y + vNormalView * mapN.z, vec3(0.0, 0.0, 1.0));
        vec3 V = safeNormalize(vViewPos, vec3(0.0, 0.0, 1.0));

        float curv = clamp(texture2D(uCurvatureMap, vUv).r, 0.0, 1.0);
        float ao = mix(0.18, 1.0, texture2D(uAoMap, vUv).r);
        float thick = texture2D(uThicknessMap, vUv).r;

        float isStem = step(0.5, vPartColor.g);
        float stemZ = vPartColor.a;

        // Fresnel grazing factor
        float ndv = clamp(dot(N, V), 0.0, 1.0);
        float fresnel = safePow(1.0 - ndv, 3.3);

        // Directional amber rim key & deep crimson fill
        vec3 keyDir = normalize(vec3(0.45, 0.70, 0.55));
        vec3 backCrimsonDir = normalize(vec3(-0.72, 0.15, -0.68));
        float keyDiff = clamp(dot(N, keyDir), 0.0, 1.0);
        float backDiff = clamp(dot(N, backCrimsonDir), 0.0, 1.0);

        // Restrained satin sheen strictly on gyral crowns (keeps deep Sylvian/sulcal basins pure obsidian)
        vec3 H = safeNormalize(keyDir + V, keyDir);
        float spec = safePow(clamp(dot(N, H), 0.0, 1.0), 26.0) * mix(0.01, 0.035, curv) * safePow(ao, 1.4);

        // Deep obsidian (#0D0809) -> Deep Burgundy (#241015) volume matching Cycles Gate R2.1 master!
        vec3 obsidian = vec3(0.0014, 0.0005, 0.0008);
        vec3 deepBurgundy = vec3(0.0085, 0.0016, 0.0032);
        vec3 warmRidge = vec3(0.024, 0.0052, 0.0028);
        vec3 amberCatch = vec3(1.0, 0.38, 0.035);
        vec3 imperialCrimson = vec3(0.095, 0.005, 0.015);

        float ridgeMask = safePow(curv, 2.5) * ao;
        vec3 baseCol = mix(obsidian, deepBurgundy, smoothstep(0.24, 0.68, curv) * ao);
        baseCol = mix(baseCol, warmRidge, ridgeMask * (0.40 + 0.60 * thick));

        // Subtle warm pulse wave traversing cortical gyri
        float brainPulse = safePow(0.5 + 0.5 * sin(dot(vWorldPos, normalize(vec3(0.55, 0.35, 0.65))) * 1.4 - uTime * 1.05), 3.0);

        vec3 col = baseCol * (0.38 + keyDiff * 0.62) * mix(0.32, 1.0, ao);
        col += imperialCrimson * backDiff * (0.22 + 0.32 * thick) * ao * mix(1.0, 1.35, uIsMobile);
        col += amberCatch * fresnel * (0.04 + ridgeMask * 0.28 + brainPulse * 0.08) * mix(1.0, 1.32, uIsMobile);
        col += vec3(0.95, 0.52, 0.14) * spec;

        // Pointer warmth interaction
        float ptrHeat = exp(-distance(vWorldPos, uPointerWorld) * 1.3) * uPointerStrength;
        col += vec3(0.14, 0.05, 0.01) * ptrHeat * ridgeMask;

        // Translucent dark crimson-obsidian glass volume alpha (lets internal tracts & embers shine through!)
        float alpha = mix(0.42, 0.84, clamp(fresnel * 0.95 + (1.0 - curv) * 0.22, 0.0, 1.0));
        if (isStem > 0.5) {
          float bottomFade = smoothstep(0.04, 0.40, stemZ);
          float topFade = 1.0 - smoothstep(0.76, 0.96, stemZ);
          alpha *= bottomFade * topFade * 0.78;
          col += vec3(0.10, 0.022, 0.008) * fresnel * bottomFade * 0.65;
        }

        gl_FragColor = vec4(col * uReveal, clamp(alpha * uReveal, 0.0, 0.92));
      }
    `,
  }) as AnatomicalVolumeShader;
}

export type OpticalRibbonShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uAlphaScale: THREE.IUniform<number>;
    uWidthScale: THREE.IUniform<number>;
    uViewBiasZ: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uIsPortraitMask: THREE.IUniform<number>;
    uIsDataStream: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

/**
 * Layer 2 & 5 & 6 — Camera-Facing Billboard Optical Ribbon Shader
 * Extrudes tapered glowing tubes in screen-tangent space cleanly across 4K/D3D11/Mobile
 * with zero 1px WebGL line aliasing, double/open-tip feather fading, and animated impulses.
 */
export function createOpticalRibbonMaterial(options: {
  alphaScale: number;
  widthScale: number;
  viewBiasZ?: number;
  isDataStream?: boolean;
}): OpticalRibbonShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: !options.isDataStream,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uTime: { value: 0 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uExposure: { value: 1.0 },
      uAlphaScale: { value: options.alphaScale },
      uWidthScale: { value: options.widthScale },
      uViewBiasZ: { value: options.viewBiasZ ?? 0.022 },
      uIsMobile: { value: 0.0 },
      uIsPortraitMask: { value: 0.0 },
      uIsDataStream: { value: options.isDataStream ? 1.0 : 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      attribute vec3 aOtherPos;
      attribute float aSide;
      attribute float aRadius;
      attribute float aProgress;
      attribute float aSeed;
      attribute float aKind;

      uniform float uTime;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;
      uniform float uWidthScale;
      uniform float uViewBiasZ;
      uniform float uIsMobile;
      uniform float uIsPortraitMask;
      uniform float uIsDataStream;

      varying float vSide;
      varying float vProgress;
      varying float vSeed;
      varying float vKind;
      varying float vPointerHeat;
      varying float vWave;
      varying float vTextMask;

      void main() {
        vSide = aSide;
        vProgress = aProgress;
        vSeed = aSeed;
        vKind = aKind;

        vec4 worldPos = modelMatrix * vec4(position, 1.0);
        vec4 worldOther = modelMatrix * vec4(aOtherPos, 1.0);
        vec4 mvPos = viewMatrix * worldPos;
        vec4 mvOther = viewMatrix * worldOther;

        // Slight camera-facing bias eliminates decimated triangle self-occlusion on front cortex
        mvPos.z += uViewBiasZ;
        mvOther.z += uViewBiasZ;

        vec2 dir2 = mvOther.xy - mvPos.xy;
        float len2 = length(dir2);
        vec2 perp = len2 > 1e-5 ? vec2(-dir2.y, dir2.x) / len2 : vec2(0.0, 1.0);

        float mobileThickness = mix(1.0, 1.34, uIsMobile);
        float minFloor = uIsDataStream > 0.5 ? 0.0055 : (uWidthScale > 4.0 ? 0.0068 : 0.0044);
        float halfW = max(aRadius * uWidthScale * mobileThickness, minFloor);
        mvPos.xy += perp * aSide * halfW;

        vPointerHeat = exp(-distance(worldPos.xyz, uPointerWorld) * 1.45) * uPointerStrength;
        vWave = safePow(0.5 + 0.5 * sin(dot(worldPos.xyz, normalize(vec3(0.55, 0.35, 0.65))) * 1.6 - uTime * 1.05 + aSeed * 1.2), 2.8);

        vec4 clipPos = projectionMatrix * mvPos;
        if (uIsDataStream > 0.5) {
          float ndcX = clipPos.x / max(clipPos.w, 0.001);
          float ndcY = clipPos.y / max(clipPos.w, 0.001);
          float deskMask = mix(0.06, 1.0, smoothstep(-0.62, 0.14, ndcX));
          float portMask = mix(0.18, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
          vTextMask = mix(deskMask, portMask, uIsPortraitMask);
        } else {
          vTextMask = 1.0;
        }

        gl_Position = clipPos;
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uTime;
      uniform float uExposure;
      uniform float uAlphaScale;
      uniform float uIsMobile;
      uniform float uReveal;

      varying float vSide;
      varying float vProgress;
      varying float vSeed;
      varying float vKind;
      varying float vPointerHeat;
      varying float vWave;
      varying float vTextMask;

      void main() {
        float radial = exp(-vSide * vSide * 2.1);
        float edgeAA = 1.0 - smoothstep(0.72, 1.0, abs(vSide));

        vec3 emberAmber = vec3(0.92, 0.34, 0.02);
        vec3 metallicGold = mix(vec3(1.04, 0.64, 0.12), vec3(1.12, 0.72, 0.18), uIsMobile);
        vec3 champagne = vec3(1.22, 0.98, 0.56);
        vec3 royalIvory = vec3(1.38, 1.24, 0.98);

        float endDist = abs(vProgress - 0.5) * 2.0; // 1 near ends, 0 mid-span
        float alphaEnv = 1.0;
        vec3 col = metallicGold;
        float speed = mix(0.24, 0.42, fract(vSeed * 3.17));
        float phase = fract(vProgress - uTime * speed + vSeed * 7.3);
        float impulse = safePow(smoothstep(0.78, 0.97, phase), 2.6) * (1.0 - smoothstep(0.97, 1.0, phase));

        if (vKind < 0.5) {
          // Primary geodesic trunks: luminous glowing golden pathways + champagne junctions
          col = mix(emberAmber, metallicGold, 0.48 + endDist * 0.50);
          col = mix(col, champagne, smoothstep(0.58, 0.98, endDist) * 0.76 + vWave * 0.32);
          col = mix(col, royalIvory, impulse * 0.95 + vPointerHeat * 0.52);
          alphaEnv = 0.95 + 0.40 * endDist;
        } else if (vKind < 1.5) {
          // Secondary bifurcating branches: bright root (u=0) -> smooth transparent feather tip (u=1)
          alphaEnv = (1.0 - smoothstep(0.45, 0.98, vProgress)) * 0.92;
          col = mix(metallicGold, emberAmber, smoothstep(0.25, 0.85, vProgress));
          col = mix(col, champagne, (1.0 - vProgress) * 0.44 + impulse * 0.72);
        } else if (vKind < 2.5) {
          // Cerebellar folia contours: symmetrical bell envelope
          alphaEnv = safePow(sin(clamp(vProgress, 0.0, 1.0) * 3.14159265), 0.70) * 0.98;
          col = mix(emberAmber, metallicGold, 0.58 + impulse * 0.42);
          col = mix(col, champagne, impulse * 0.70);
        } else if (vKind < 3.5) {
          // Brainstem helical cords: gentle entry at pons (0) + visible glowing taper down stem (1)
          float topIn = smoothstep(0.0, 0.12, vProgress);
          float botOut = 1.0 - smoothstep(0.62, 0.99, vProgress);
          alphaEnv = topIn * botOut * 1.15;
          col = mix(emberAmber, metallicGold, topIn * 0.72);
          col = mix(col, champagne, impulse * 0.70);
        } else {
          // Background orbital data streams: continuous wispy golden light arcs + bright traveling energy packets
          float streamBell = smoothstep(0.0, 0.18, vProgress) * (1.0 - smoothstep(0.82, 1.0, vProgress));
          float streamPhase = fract(vProgress - uTime * (0.14 + vSeed * 0.10) + vSeed * 11.7);
          float packet = safePow(smoothstep(0.82, 0.98, streamPhase), 2.8) * (1.0 - smoothstep(0.98, 1.0, streamPhase));
          alphaEnv = streamBell * (0.48 + packet * 1.55) * vTextMask;
          col = mix(emberAmber * 0.95, champagne, packet * 0.95);
          impulse = packet * 1.35;
        }

        float hdr = (1.08 + impulse * 1.65 + vWave * 0.42 + vPointerHeat * 0.95) * uExposure;
        float alpha = radial * edgeAA * alphaEnv * (0.76 + impulse * 0.65) * uAlphaScale * uReveal;

        gl_FragColor = vec4(col * hdr, clamp(alpha, 0.0, 0.95));
      }
    `,
  }) as OpticalRibbonShader;
}

export type TertiaryMicrofiberShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

/**
 * Layer 2 — Tertiary Cortical Microfiber Silk Weave (hair-thin double-faded contours)
 */
export function createTertiaryMicrofiberMaterial(): TertiaryMicrofiberShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      attribute float aProgress;
      attribute float aSeed;

      varying float vProgress;
      varying float vSeed;

      void main() {
        vProgress = aProgress;
        vSeed = aSeed;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        mvPos.z += 0.015;
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uTime;
      uniform float uExposure;
      uniform float uIsMobile;
      uniform float uReveal;

      varying float vProgress;
      varying float vSeed;

      void main() {
        float bell = safePow(sin(clamp(vProgress, 0.0, 1.0) * 3.14159265), 1.15);
        float shimmer = 0.72 + 0.28 * sin(uTime * 1.1 + vSeed * 19.0 + vProgress * 5.0);
        vec3 amberSilk = mix(vec3(0.76, 0.26, 0.015), vec3(0.95, 0.44, 0.05), bell);
        float alpha = bell * shimmer * mix(0.22, 0.30, uIsMobile) * uReveal;
        gl_FragColor = vec4(amberSilk * uExposure * 0.85, clamp(alpha, 0.0, 0.60));
      }
    `,
  }) as TertiaryMicrofiberShader;
}

export type InstancedSynapticHubShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

/**
 * Layer 3 — Instanced Tiered Synaptic Hubs (1 draw call for all 47 hubs)
 * Compact Royal Ivory pinhole cores, steep exponential amber haloes, and 6-spoke starburst diffraction.
 */
export function createInstancedSynapticHubMaterial(): InstancedSynapticHubShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uExposure: { value: 1.0 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      attribute vec3 aHubPos;
      attribute float aTier;
      attribute float aSeed;

      uniform float uTime;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;
      uniform float uIsMobile;

      varying vec2 vUv;
      varying float vTier;
      varying float vPulse;
      varying float vPointerHeat;
      varying float vSeed;

      void main() {
        vUv = uv;
        vTier = aTier;
        vSeed = aSeed;

        // Independent staggered organic neural activation per hub
        float wave = safePow(0.5 + 0.5 * sin(uTime * mix(1.05, 1.75, aSeed) + aSeed * 18.85), 3.0);
        vPulse = wave;

        vec4 hubWorld = modelMatrix * vec4(aHubPos, 1.0);
        vPointerHeat = exp(-distance(hubWorld.xyz, uPointerWorld) * 1.45) * uPointerStrength;

        // Screen-aligned billboard quad around projected hub view center
        vec4 mvCenter = viewMatrix * hubWorld;
        mvCenter.z += 0.036;

        // Tier scales matching Gate R2.1: 0=Minor, 1=Mid, 2=Hero
        float baseRadius = aTier > 1.5 ? 0.165 : (aTier > 0.5 ? 0.105 : 0.068);
        float radius = baseRadius * (0.90 + wave * 0.28 + vPointerHeat * 0.35) * mix(1.0, 1.18, uIsMobile);
        mvCenter.xy += position.xy * radius;

        gl_Position = projectionMatrix * mvCenter;
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uExposure;
      uniform float uIsMobile;
      uniform float uReveal;

      varying vec2 vUv;
      varying float vTier;
      varying float vPulse;
      varying float vPointerHeat;
      varying float vSeed;

      void main() {
        vec2 p = vUv * 2.0 - 1.0;
        float dist = length(p);
        if (dist > 1.0) discard;

        // Pinhole bright core (strictly small radius, never oversized white sphere!)
        float coreFalloff = vTier > 1.5 ? 16.0 : (vTier > 0.5 ? 18.0 : 20.0);
        float pinhole = exp(-dist * dist * coreFalloff * 2.4);

        // Steep exponential orange-amber radial halo
        float halo = exp(-dist * 5.2) * (vTier > 1.5 ? 0.72 : (vTier > 0.5 ? 0.52 : 0.34));

        // Subtle 6-spoke optical starburst diffraction strictly on Hero (2) and Mid (1) hubs
        // Guard atan(0, 0) at exact hub center so D3D11/Intel drivers never produce NaN into Bloom FBOs
        float angle = (dist > 1e-4 ? atan(p.y, p.x) : 0.0) + vSeed * 0.4 + 0.38;
        float rays = safePow(abs(cos(angle * 3.0)), 24.0) * exp(-dist * 3.8);
        float starWeight = vTier > 1.5 ? 0.78 : (vTier > 0.5 ? 0.25 : 0.0);

        float edgeAA = 1.0 - smoothstep(0.72, 1.0, dist);
        float shape = (pinhole + halo + rays * starWeight) * edgeAA;

        vec3 warmAmber = vec3(1.0, 0.38, 0.03);
        vec3 champagne = vec3(1.08, 0.88, 0.48);
        vec3 royalIvory = vec3(1.36, 1.24, 1.06);

        vec3 col = mix(warmAmber, champagne, smoothstep(0.08, 0.65, pinhole + rays * starWeight * 0.5));
        col = mix(col, royalIvory, clamp(pinhole * (0.72 + vPulse * 0.40 + vPointerHeat * 0.35), 0.0, 1.0));

        float tierEnergy = vTier > 1.5 ? 1.55 : (vTier > 0.5 ? 1.05 : 0.68);
        float hdr = (tierEnergy + vPulse * 0.85 + vPointerHeat * 0.95) * uExposure * (0.45 + 0.55 * uReveal);
        float alpha = clamp(shape * (0.68 + vPulse * 0.32) * uReveal, 0.0, 0.95);

        gl_FragColor = vec4(col * hdr, alpha);
      }
    `,
  }) as InstancedSynapticHubShader;
}

export type ClusteredParticleShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPixelRatio: THREE.IUniform<number>;
    uBaseSize: THREE.IUniform<number>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

/**
 * Layer 4 & 5 — GPU-Driven Clustered Ember Micro-Particles
 * Distributes fine gold, amber, champagne & rare ivory embers around primary fibers,
 * hub convergence basins, gyral crests, corona radiata interior, and dissolving brainstem.
 */
export function createClusteredParticleMaterial(isInterior = false): ClusteredParticleShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: !isInterior,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uBaseSize: { value: isInterior ? 8.6 : 7.6 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      attribute float aSize;
      attribute float aSeed;
      attribute float aIsStem;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform float uBaseSize;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;
      uniform float uIsMobile;

      varying float vSeed;
      varying float vWave;
      varying float vPointerHeat;
      varying float vAlpha;

      void main() {
        vSeed = aSeed;
        vec3 pos = position;
        // Subtle GPU organic Brownian shimmer + downward stem mist drift
        pos.x += sin(uTime * 0.55 + aSeed * 19.0) * 0.008;
        pos.y += cos(uTime * 0.48 + aSeed * 13.0) * 0.008 - aIsStem * fract(uTime * 0.08 + aSeed) * 0.045;
        pos.z += sin(uTime * 0.52 + aSeed * 17.0) * 0.008;

        vec4 worldPos = modelMatrix * vec4(pos, 1.0);
        vWave = safePow(0.5 + 0.5 * sin(dot(worldPos.xyz, normalize(vec3(0.55, 0.35, 0.65))) * 1.55 - uTime * 1.05 + aSeed * 3.14), 2.6);
        vPointerHeat = exp(-distance(worldPos.xyz, uPointerWorld) * 1.45) * uPointerStrength;

        vec4 mvPos = viewMatrix * worldPos;
        ${isInterior ? "" : "mvPos.z += 0.016;"}

        float stemFade = aIsStem > 0.5 ? (1.0 - smoothstep(-1.15, -0.75, -pos.y)) : 1.0;
        vAlpha = smoothstep(14.5, 2.2, -mvPos.z) * (0.58 + vWave * 0.42) * stemFade;

        gl_Position = projectionMatrix * mvPos;
        float ptSize = (uBaseSize * clamp(aSize, 0.55, 2.2) * (0.85 + vWave * 0.42 + vPointerHeat * 0.50) * uPixelRatio) / max(-mvPos.z, 1.4);
        gl_PointSize = clamp(ptSize * mix(1.0, 1.28, uIsMobile), 1.7, mix(8.5, 10.0, uIsMobile));
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uExposure;
      uniform float uIsMobile;
      uniform float uReveal;

      varying float vSeed;
      varying float vWave;
      varying float vPointerHeat;
      varying float vAlpha;

      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;

        float edgeAA = 1.0 - smoothstep(0.36, 0.50, d);
        float core = exp(-d * 8.4);
        float halo = exp(-d * 3.8) * 0.34;

        vec3 emberAmber = vec3(0.88, 0.30, 0.015);
        vec3 metallicGold = vec3(0.98, 0.58, 0.10);
        vec3 champagne = vec3(1.10, 0.90, 0.56);
        vec3 ivory = vec3(1.25, 1.15, 0.96);

        vec3 col = mix(emberAmber, metallicGold, smoothstep(0.25, 0.72, vSeed));
        col = mix(col, champagne, smoothstep(0.76, 0.96, vSeed) + vWave * 0.25);
        col = mix(col, ivory, smoothstep(0.95, 1.0, vSeed) * 0.65 + vPointerHeat * 0.55);

        float hdr = (0.86 + vWave * 0.72 + vPointerHeat * 0.85) * uExposure * mix(1.0, 1.15, uIsMobile);
        gl_FragColor = vec4(col * hdr, clamp((core + halo) * edgeAA * vAlpha * uReveal, 0.0, 0.90));
      }
    `,
  }) as ClusteredParticleShader;
}

export type FlowingCurrentParticleShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPixelRatio: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uIsPortraitMask: THREE.IUniform<number>;
  };
};

export function createFlowingCurrentParticleMaterial(): FlowingCurrentParticleShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    depthTest: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uIsPortraitMask: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      attribute vec3 aTangent;
      attribute float aProgress;
      attribute float aSpeed;
      attribute float aSeed;
      attribute float aSize;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform float uIsPortraitMask;

      varying float vAlpha;
      varying float vPulse;

      void main() {
        float cycle = fract(aProgress + uTime * aSpeed * 0.30);
        vec3 pos = position + aTangent * ((cycle - aProgress) * 0.38);

        float endFade = smoothstep(0.0, 0.16, aProgress) * (1.0 - smoothstep(0.84, 1.0, aProgress));
        float packet = safePow(0.5 + 0.5 * sin((aProgress - uTime * aSpeed * 0.95 + aSeed * 11.7) * 6.283), 4.0);

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        vec4 clipPos = projectionMatrix * mvPosition;
        float ndcX = clipPos.x / max(clipPos.w, 0.001);
        float ndcY = clipPos.y / max(clipPos.w, 0.001);

        float desktopMask = mix(0.06, 1.0, smoothstep(-0.62, 0.14, ndcX));
        float portraitMask = mix(0.18, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
        float textMask = mix(desktopMask, portraitMask, uIsPortraitMask);

        vPulse = packet;
        vAlpha = endFade * (0.14 + packet * 0.95) * textMask;

        gl_Position = clipPos;
        gl_PointSize = clamp((10.5 * clamp(aSize, 0.6, 1.8) * (0.58 + packet * 0.85) * uPixelRatio) / max(-mvPosition.z, 1.4), 1.8, 10.5);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uExposure;
      uniform float uIsMobile;

      varying float vAlpha;
      varying float vPulse;

      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;

        float edgeAA = 1.0 - smoothstep(0.36, 0.50, d);
        float core = exp(-d * 7.0);
        float halo = exp(-d * 3.4) * 0.34;
        vec3 gold = mix(vec3(0.92, 0.56, 0.10), vec3(1.00, 0.64, 0.14), uIsMobile);
        vec3 ivory = vec3(1.28, 1.15, 0.92);
        vec3 col = mix(gold, ivory, smoothstep(0.35, 1.0, vPulse));

        gl_FragColor = vec4(col * (0.95 + vPulse * 1.25) * uExposure, clamp((core + halo) * edgeAA * vAlpha, 0.0, 0.90));
      }
    `,
  }) as FlowingCurrentParticleShader;
}

export type DeepAtmosphereShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uAspect: THREE.IUniform<number>;
    uBrainScreenUv: THREE.IUniform<THREE.Vector2>;
    uPointerNdc: THREE.IUniform<THREE.Vector2>;
    uIsMobile: THREE.IUniform<number>;
    uIsPortraitMask: THREE.IUniform<number>;
  };
};

/**
 * Layer 6 — Full-Viewport Deep Crimson, Burgundy & Obsidian Atmospheric Backdrop
 */
export function createDeepAtmosphereMaterial(): DeepAtmosphereShader {
  return new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uAspect: { value: 1.77 },
      uBrainScreenUv: { value: new THREE.Vector2(0.68, 0.5) },
      uPointerNdc: { value: new THREE.Vector2(0, 0) },
      uIsMobile: { value: 0.0 },
      uIsPortraitMask: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position.xy, 0.9999, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uTime;
      uniform float uAspect;
      uniform vec2 uBrainScreenUv;
      uniform vec2 uPointerNdc;
      uniform float uIsMobile;
      uniform float uIsPortraitMask;

      varying vec2 vUv;

      float hash21(vec2 p) {
        p = fract(p * vec2(123.34, 456.21));
        p += dot(p, p + 45.32);
        return fract(p.x * p.y);
      }

      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
          mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
          u.y
        );
      }

      float fbm(vec2 p) {
        float v = 0.0;
        float amp = 0.5;
        for (int i = 0; i < 4; i++) {
          v += amp * noise(p);
          p *= 2.02;
          amp *= 0.5;
        }
        return v;
      }

      void main() {
        vec2 uv = vUv;
        vec2 aspectUv = vec2((uv.x - 0.5) * uAspect, uv.y - 0.5);
        vec2 brainAspect = vec2((uBrainScreenUv.x - 0.5) * uAspect, uBrainScreenUv.y - 0.5);

        float n1 = fbm(aspectUv * 1.4 + vec2(uTime * 0.016, -uTime * 0.011));
        float n2 = fbm(aspectUv * 2.5 - vec2(uTime * 0.012, uTime * 0.015) + n1 * 0.65);

        float distBrain = length(aspectUv - brainAspect);
        float brainAura = exp(-distBrain * distBrain * mix(2.2, 1.85, uIsMobile));
        float outerScatter = exp(-distBrain * 1.1) * (0.45 + 0.55 * n2);

        vec2 ptrUv = uPointerNdc * 0.5 + 0.5;
        float ptrDist = length(aspectUv - vec2((ptrUv.x - 0.5) * uAspect, ptrUv.y - 0.5));
        float ptrGlow = exp(-ptrDist * ptrDist * 4.5) * 0.12;

        float desktopDim = mix(0.18, 1.0, smoothstep(0.18, 0.62, uv.x));
        float mobileBand = smoothstep(0.0, 0.26, uv.y) * smoothstep(1.0, 0.72, uv.y);
        float portraitDim = mix(0.42, 1.0, mobileBand);
        float textDim = mix(desktopDim, portraitDim, uIsPortraitMask);

        vec3 obsidian = vec3(0.0018, 0.0007, 0.0010);
        vec3 deepBurgundy = vec3(0.0048, 0.0008, 0.0018);
        vec3 imperialCrimson = vec3(0.036, 0.0022, 0.0072);
        vec3 warmAmberHint = vec3(0.014, 0.0045, 0.0012);

        vec3 color = obsidian;
        color += deepBurgundy * (0.35 + n1 * 0.75) * (0.30 + 0.70 * textDim);
        color += imperialCrimson * (brainAura * mix(1.05, 1.75, uIsMobile) + outerScatter * mix(0.22, 0.45, uIsMobile) * textDim + ptrGlow);
        color += warmAmberHint * safePow(brainAura, 2.5) * mix(0.35, 0.75, uIsMobile);

        float edgeVignette = smoothstep(1.38, 0.20, length((uv - 0.5) * vec2(1.18, 1.22)));
        color = mix(obsidian, color, 0.26 + 0.74 * edgeVignette);

        gl_FragColor = vec4(color, 1.0);
      }
    `,
  }) as DeepAtmosphereShader;
}

export type CrimsonAuraShader = THREE.ShaderMaterial & {
  uniforms: {
    uIsMobile: THREE.IUniform<number>;
  };
};

export function createCrimsonAuraMaterial(): CrimsonAuraShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uIsMobile: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      ${GLSL_SAFE_MATH}
      uniform float uIsMobile;
      varying vec2 vUv;
      void main() {
        vec2 p = (vUv - vec2(0.5)) * 2.0;
        float r = length(p);
        if (r > 1.0) discard;

        float falloff = safePow(1.0 - r, mix(2.5, 2.0, uIsMobile));
        vec3 deepCrimson = vec3(0.22, 0.018, 0.048) * mix(1.0, 1.55, uIsMobile);
        vec3 warmBurgundy = vec3(0.09, 0.010, 0.024) * mix(1.0, 1.4, uIsMobile);
        vec3 amberHint = vec3(0.14, 0.055, 0.012) * mix(1.0, 1.6, uIsMobile);

        vec3 col = mix(warmBurgundy, deepCrimson, smoothstep(0.15, 0.65, 1.0 - r));
        col += amberHint * safePow(1.0 - r * 1.55, 2.4);

        gl_FragColor = vec4(col, falloff * mix(0.42, 0.68, uIsMobile));
      }
    `,
  }) as CrimsonAuraShader;
}

export type AtmosphericDustShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPixelRatio: THREE.IUniform<number>;
    uParallax: THREE.IUniform<THREE.Vector2>;
    uSpreadX: THREE.IUniform<number>;
    uBokehSoftness: THREE.IUniform<number>;
    uAlphaScale: THREE.IUniform<number>;
    uIsPortraitMask: THREE.IUniform<number>;
  };
};

export function createAtmosphericDustMaterial(
  bokehSoftness = 0.0,
  alphaScale = 1.0,
): AtmosphericDustShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uParallax: { value: new THREE.Vector2(0, 0) },
      uSpreadX: { value: 1.0 },
      uBokehSoftness: { value: bokehSoftness },
      uAlphaScale: { value: alphaScale },
      uIsPortraitMask: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      attribute float aSeed;
      attribute float aTint;
      attribute float aDepth;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform vec2 uParallax;
      uniform float uSpreadX;
      uniform float uBokehSoftness;
      uniform float uAlphaScale;
      uniform float uIsPortraitMask;

      varying float vAlpha;
      varying float vTint;
      varying float vBokeh;

      void main() {
        vTint = aTint;
        vBokeh = uBokehSoftness;

        vec3 pos = position;
        pos.x *= uSpreadX;
        pos.y += sin(uTime * 0.20 + aSeed * 12.0) * 0.16;
        pos.x += cos(uTime * 0.15 + aSeed * 9.0) * 0.12;
        pos.xy += uParallax * aDepth;

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        float dist = -mvPosition.z;
        vec4 clipPos = projectionMatrix * mvPosition;
        float ndcX = clipPos.x / max(clipPos.w, 0.001);
        float ndcY = clipPos.y / max(clipPos.w, 0.001);

        float desktopMask = mix(0.14, 1.0, smoothstep(-0.68, 0.12, ndcX));
        float mobileMask = mix(0.24, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
        float textMask = mix(desktopMask, mobileMask, uIsPortraitMask);
        vAlpha = smoothstep(18.5, 3.0, dist) * 0.36 * textMask * uAlphaScale;

        gl_Position = clipPos;
        float basePt = mix(7.5, 14.5, uBokehSoftness);
        gl_PointSize = clamp((basePt * (0.45 + aSeed * 0.85) * uPixelRatio) / max(dist, 1.2), 1.0, 13.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vAlpha;
      varying float vTint;
      varying float vBokeh;

      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float glow = exp(-d * mix(6.8, 3.6, vBokeh));
        vec3 gold = vec3(0.95, 0.58, 0.14);
        vec3 crimson = vec3(0.76, 0.14, 0.26);
        vec3 col = mix(gold, crimson, vTint);
        gl_FragColor = vec4(col, glow * vAlpha);
      }
    `,
  }) as AtmosphericDustShader;
}
