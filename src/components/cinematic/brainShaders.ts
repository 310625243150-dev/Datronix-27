import * as THREE from "three";

export type CorticalParticleShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPixelRatio: THREE.IUniform<number>;
    uBaseSize: THREE.IUniform<number>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uFocusPlaneZ: THREE.IUniform<number>;
    uFocusRange: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
  };
};

export function createCorticalParticleMaterial(): CorticalParticleShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uBaseSize: { value: 4.8 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uFocusPlaneZ: { value: 0.25 },
      uFocusRange: { value: 3.3 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      attribute vec3 aNormal;
      attribute float aSulc;
      attribute float aSeed;
      attribute float aLayer;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform float uBaseSize;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;
      uniform float uFocusPlaneZ;
      uniform float uFocusRange;

      varying float vSulc;
      varying float vWave;
      varying float vKeyLight;
      varying float vPointerHeat;
      varying float vRim;
      varying float vDofSoftness;
      varying float vDepthAlpha;

      void main() {
        vSulc = aSulc;

        // Subtle organic cortical poise along normal (keeps particles slightly above occluder)
        float breath = sin(uTime * 0.9 + aSeed * 15.7) * 0.005 + 0.015;
        vec3 pos = position + aNormal * breath;

        // Coordinated neural activity wave across hemispheres
        float waveA = pow(0.5 + 0.5 * sin(dot(pos, normalize(vec3(0.65, 0.42, 0.63))) * 2.1 - uTime * 1.1), 3.0);
        float waveB = pow(0.5 + 0.5 * sin(dot(pos, normalize(vec3(-0.5, 0.6, 0.62))) * 1.8 - uTime * 0.78 + 1.4), 3.0);
        vWave = clamp(waveA * 0.75 + waveB * 0.45, 0.0, 1.0);

        vec3 worldNormal = normalize(mat3(modelMatrix) * aNormal);
        vec3 keyDir = normalize(vec3(0.52, 0.72, 0.58));
        vKeyLight = clamp(dot(worldNormal, keyDir) * 0.5 + 0.5, 0.0, 1.0);

        float distPointer = distance(pos, uPointerWorld);
        vPointerHeat = exp(-distPointer * 1.85) * uPointerStrength;

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        vec3 viewNormal = normalize(normalMatrix * aNormal);
        vec3 viewDir = normalize(-mvPosition.xyz);

        vRim = clamp(abs(dot(viewNormal, viewDir)), 0.0, 1.0);

        float distFromCamera = -mvPosition.z;
        float focalOffset = abs((mvPosition.z + uFocusPlaneZ) / max(uFocusRange, 0.5));
        vDofSoftness = clamp(focalOffset, 0.0, 1.0);
        vDepthAlpha = smoothstep(14.0, 2.2, distFromCamera);

        float sizeBoost = 0.62 + aLayer * 0.45 + aSulc * 0.42 + vWave * 0.28 + vPointerHeat * 0.45;
        gl_Position = projectionMatrix * mvPosition;
        gl_PointSize = clamp((uBaseSize * sizeBoost * uPixelRatio) / max(-mvPosition.z, 1.4), 1.1, 6.8);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uExposure;
      uniform float uIsMobile;
      uniform float uReveal;

      varying float vSulc;
      varying float vWave;
      varying float vKeyLight;
      varying float vPointerHeat;
      varying float vRim;
      varying float vDofSoftness;
      varying float vDepthAlpha;

      void main() {
        vec2 uv = gl_PointCoord - vec2(0.5);
        float dist = length(uv);
        if (dist > 0.5) discard;

        float core = pow(1.0 - smoothstep(0.02, 0.36, dist), 2.0);
        float halo = exp(-dist * mix(8.2, 4.6, max(vDofSoftness, uIsMobile * 0.72))) * mix(0.28, 0.46, uIsMobile);
        float shape = core * 0.8 + halo;

        vec3 crimsonRim = vec3(0.78, 0.10, 0.22);
        vec3 metallicGold = mix(vec3(0.86, 0.56, 0.12), vec3(0.98, 0.66, 0.16), uIsMobile);
        vec3 champagne = mix(vec3(1.12, 0.90, 0.50), vec3(1.15, 0.92, 0.52), uIsMobile);

        vec3 baseColor = mix(crimsonRim, metallicGold, smoothstep(0.18, 0.72, vSulc * 0.75 + vKeyLight * 0.25));
        baseColor = mix(baseColor, champagne, smoothstep(0.58, 1.0, vSulc * vKeyLight * 1.18 + vWave * 0.24));
        baseColor += metallicGold * (vWave * 0.48);
        baseColor += champagne * (vPointerHeat * 0.92);

        // Damp grazing silhouette stacking (vRim holds front-facing cosine here) & carve dark sulcal grooves
        float edgeDeStack = mix(0.14, 1.0, smoothstep(0.05, 0.52, vRim));
        float gyriMask = mix(0.14, 1.0, smoothstep(0.24, 0.84, vSulc));
        float edgeAA = 1.0 - smoothstep(0.36, 0.50, dist);
        float hdr = (0.52 + vKeyLight * 0.36 + vSulc * 0.42 + vWave * 0.56 + vPointerHeat * 0.88) * uExposure * (0.45 + 0.55 * uReveal);
        float alpha = shape * edgeAA * (0.08 + vSulc * 0.24 + vKeyLight * 0.14 + vWave * 0.22 + vPointerHeat * 0.30) * edgeDeStack * gyriMask * vDepthAlpha * uReveal;
        alpha *= mix(1.0, 0.68, vDofSoftness);

        gl_FragColor = vec4(baseColor * hdr, clamp(alpha, 0.0, 0.88));
      }
    `,
  }) as CorticalParticleShader;
}

export type VolumetricCoreParticleShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPixelRatio: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
  };
};

/**
 * Layer 2 — Volumetric Data Particles filling interior brain volume (rendered before depth-only shell).
 */
export function createVolumetricCoreParticleMaterial(): VolumetricCoreParticleShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uExposure: { value: 1.0 },
      uReveal: { value: 1.0 },
      uIsMobile: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      attribute float aDepthWeight;
      attribute float aSeed;
      attribute float aSize;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform float uIsMobile;

      varying float vWave;
      varying float vDepthWeight;
      varying float vAlpha;

      void main() {
        vDepthWeight = aDepthWeight;
        vec3 pos = position;
        pos.x += sin(uTime * 0.36 + aSeed * 19.0) * 0.022;
        pos.y += cos(uTime * 0.32 + aSeed * 13.0) * 0.022;
        pos.z += sin(uTime * 0.29 + aSeed * 17.0) * 0.022;

        float w1 = pow(0.5 + 0.5 * sin(dot(pos, normalize(vec3(0.55, 0.48, 0.68))) * 2.2 - uTime * 0.95), 2.5);
        float w2 = pow(0.5 + 0.5 * sin(length(pos) * 3.0 - uTime * 0.72 + aSeed * 3.14), 2.2);
        vWave = clamp(w1 * 0.65 + w2 * 0.42, 0.0, 1.0);

        // Attenuate dense overlap near the exact core centroid so mobile/desktop centres stay airy and crisp
        float radialSpread = smoothstep(0.08, 0.78, length(position));
        float centerDamp = mix(0.36, 1.0, radialSpread);

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        float distFromCamera = -mvPosition.z;
        vAlpha = smoothstep(14.5, 2.5, distFromCamera) * centerDamp * (mix(0.28, 0.34, uIsMobile) + aDepthWeight * 0.38 + vWave * 0.36);

        gl_Position = projectionMatrix * mvPosition;
        float ptBase = mix(6.2, 8.2, uIsMobile);
        gl_PointSize = clamp((ptBase * aSize * (0.76 + vWave * 0.42) * uPixelRatio) / max(-mvPosition.z, 1.4), 1.4, mix(8.0, 9.6, uIsMobile));
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uExposure;
      uniform float uReveal;
      uniform float uIsMobile;

      varying float vWave;
      varying float vDepthWeight;
      varying float vAlpha;

      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;

        float edgeAA = 1.0 - smoothstep(0.36, 0.50, d);
        float core = exp(-d * 7.0);
        float halo = exp(-d * mix(3.8, 3.1, uIsMobile)) * mix(0.32, 0.48, uIsMobile);

        vec3 crimson = vec3(0.72, 0.09, 0.20);
        vec3 gold = mix(vec3(0.84, 0.54, 0.12), vec3(0.96, 0.64, 0.15), uIsMobile);
        vec3 champagne = vec3(1.10, 0.88, 0.48);

        vec3 col = mix(crimson, gold, 0.45 + vDepthWeight * 0.45);
        col = mix(col, champagne, clamp(vWave * 0.62, 0.0, 1.0));

        float hdr = (0.94 + vWave * 0.86) * uExposure * mix(1.0, 1.08, uIsMobile) * (0.45 + 0.55 * uReveal);
        gl_FragColor = vec4(col * hdr, clamp((core + halo) * edgeAA * vAlpha * uReveal, 0.0, 0.88));
      }
    `,
  }) as VolumetricCoreParticleShader;
}

export type SynapticHubShader = THREE.ShaderMaterial & {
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

export function createSynapticHubMaterial(): SynapticHubShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uBaseSize: { value: 17.5 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uReveal: { value: 1.0 },
    },
    vertexShader: /* glsl */ `
      attribute vec3 aNormal;
      attribute float aSeed;

      uniform float uTime;
      uniform float uPixelRatio;
      uniform float uBaseSize;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;

      varying float vPulse;
      varying float vPointerHeat;
      varying float vDepthAlpha;

      void main() {
        float wave = pow(0.5 + 0.5 * sin(dot(position, normalize(vec3(0.6, 0.45, 0.65))) * 2.0 - uTime * 1.1 + aSeed * 1.5), 2.5);
        vPulse = wave;
        vPointerHeat = exp(-distance(position, uPointerWorld) * 1.7) * uPointerStrength;

        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        vDepthAlpha = smoothstep(13.5, 2.2, -mvPosition.z);

        float sizeBoost = 0.80 + vPulse * 0.52 + vPointerHeat * 0.6;
        gl_Position = projectionMatrix * mvPosition;
        gl_PointSize = clamp((uBaseSize * sizeBoost * uPixelRatio) / max(-mvPosition.z, 1.4), 3.2, 22.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uExposure;
      uniform float uIsMobile;
      uniform float uReveal;

      varying float vPulse;
      varying float vPointerHeat;
      varying float vDepthAlpha;

      void main() {
        vec2 uv = gl_PointCoord - vec2(0.5);
        float dist = length(uv);
        if (dist > 0.5) discard;

        float edgeAA = 1.0 - smoothstep(0.38, 0.50, dist);
        float core = exp(-dist * 11.2);
        float halo = exp(-dist * mix(4.6, 3.6, uIsMobile)) * mix(0.36, 0.52, uIsMobile);
        float star = exp(-abs(uv.x) * 28.0) * exp(-abs(uv.y) * 9.0) * 0.28 +
                     exp(-abs(uv.y) * 28.0) * exp(-abs(uv.x) * 9.0) * 0.28;
        float shape = (core + halo + star) * edgeAA;

        vec3 metallicGold = mix(vec3(0.88, 0.60, 0.14), vec3(0.98, 0.68, 0.18), uIsMobile);
        vec3 champagne = mix(vec3(1.12, 0.92, 0.56), vec3(1.14, 0.92, 0.54), uIsMobile);
        vec3 ivory = vec3(1.28, 1.18, 1.04);
        vec3 color = mix(metallicGold, champagne, clamp(vPulse * 0.78 + vPointerHeat, 0.0, 1.0));
        color = mix(color, ivory, smoothstep(0.68, 1.0, vPulse + vPointerHeat * 0.5) * core * 0.78);

        float hdr = (1.18 + vPulse * 1.15 + vPointerHeat * 1.15) * uExposure * (0.45 + 0.55 * uReveal);
        float alpha = clamp(shape * (0.58 + vPulse * 0.40) * vDepthAlpha * uReveal, 0.0, 0.94);

        gl_FragColor = vec4(color * hdr, alpha);
      }
    `,
  }) as SynapticHubShader;
}

export type PathwayImpulseShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uPointerWorld: THREE.IUniform<THREE.Vector3>;
    uPointerStrength: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uHierarchyScale: THREE.IUniform<number>;
    uReveal: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
  };
};

export function createPathwayImpulseMaterial(
  hierarchyScale: number,
): PathwayImpulseShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPointerWorld: { value: new THREE.Vector3(0, 0, 1.5) },
      uPointerStrength: { value: 0 },
      uExposure: { value: 1.0 },
      uHierarchyScale: { value: hierarchyScale },
      uReveal: { value: 1.0 },
      uIsMobile: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      attribute float aProgress;
      attribute float aSeed;
      attribute float aIsBridge;

      uniform float uTime;
      uniform vec3 uPointerWorld;
      uniform float uPointerStrength;

      varying float vProgress;
      varying float vSeed;
      varying float vBridge;
      varying float vRegionWave;
      varying float vPointerHeat;
      varying float vFacing;
      varying float vGrazing;

      void main() {
        vProgress = aProgress;
        vSeed = aSeed;
        vBridge = aIsBridge;
        vRegionWave = pow(0.5 + 0.5 * sin(dot(position, normalize(vec3(0.65, 0.4, 0.64))) * 2.0 - uTime * 1.1), 2.6);
        vPointerHeat = exp(-distance(position, uPointerWorld) * 1.65) * uPointerStrength;

        // Subtle directional illumination + view-space grazing angle anti-stacking
        vec3 nApprox = normalize(position + vec3(0.0001));
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vec3 viewN = normalize(normalMatrix * nApprox);
        vec3 viewD = normalize(-mvPos.xyz);
        vGrazing = abs(dot(viewN, viewD));
        vFacing = clamp(dot(normalize(mat3(modelMatrix) * nApprox), normalize(vec3(0.45, 0.65, 0.6))) * 0.5 + 0.5, 0.0, 1.0);

        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uExposure;
      uniform float uHierarchyScale;
      uniform float uReveal;
      uniform float uIsMobile;

      varying float vProgress;
      varying float vSeed;
      varying float vBridge;
      varying float vRegionWave;
      varying float vPointerHeat;
      varying float vFacing;
      varying float vGrazing;

      void main() {
        // Coordinated 1.8s-3.6s slow, composed impulse cycles per pathway
        float isTrunk = step(1.5, vBridge);
        float speed = mix(0.24, 0.44, fract(vSeed * 1.7 + vBridge * 0.25));
        float phase = fract(vProgress - uTime * speed + vSeed * 5.0);

        float impulseHead = pow(smoothstep(0.78, 0.98, phase), 2.5) * (1.0 - smoothstep(0.98, 1.0, phase));
        float impulseWake = smoothstep(0.56, 0.88, phase) * (1.0 - smoothstep(0.92, 1.0, phase));

        // 3D depth contrast: shaded valleys hold deep bronze-crimson, facing folds shine metallic gold
        vec3 crimsonShadow = vec3(0.44, 0.06, 0.12);
        vec3 fineGold = mix(vec3(0.84, 0.53, 0.10), vec3(0.96, 0.64, 0.14), uIsMobile);
        vec3 champagneHighlight = mix(vec3(1.08, 0.86, 0.46), vec3(1.12, 0.88, 0.46), uIsMobile);
        vec3 ivoryPeak = vec3(1.26, 1.14, 0.96);

        float facingContrast = pow(vFacing, 1.35);
        vec3 color = mix(crimsonShadow, fineGold, 0.36 + facingContrast * 0.64);
        color = mix(color, champagneHighlight, clamp(isTrunk * 0.32 + vRegionWave * 0.44 + impulseWake * 0.52 + vPointerHeat * 0.65, 0.0, 1.0));
        color = mix(color, ivoryPeak, clamp(impulseHead * 1.10 + pow(vRegionWave, 2.2) * 0.32 + vPointerHeat * 0.45, 0.0, 1.0));
        if (vBridge > 0.5 && vBridge < 1.5) {
          color = mix(color, champagneHighlight, 0.22);
        }

        float trunkBoost = mix(1.0, 1.32, isTrunk);
        float edgeDamp = mix(0.24, 1.0, smoothstep(0.06, 0.52, vGrazing));
        float baseAlpha = (mix(0.14, 0.22, clamp(vBridge, 0.0, 1.0)) + facingContrast * 0.16 + vRegionWave * 0.15 + vPointerHeat * 0.26) * uHierarchyScale * trunkBoost * edgeDamp;
        float alpha = (baseAlpha + impulseHead * 0.78 * uHierarchyScale * trunkBoost * mix(0.45, 1.0, edgeDamp)) * uReveal;
        float hdr = (0.72 + facingContrast * 0.34 + vRegionWave * 0.40 + impulseHead * 1.75 + vPointerHeat * 0.98 + isTrunk * 0.18) * uExposure * (0.45 + 0.55 * uReveal);

        gl_FragColor = vec4(color * hdr, clamp(alpha, 0.0, 0.94));
      }
    `,
  }) as PathwayImpulseShader;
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
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: 1 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uIsPortraitMask: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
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
        float cycle = fract(aProgress + uTime * aSpeed * 0.34);
        float drift = sin(cycle * 3.14159265) * 0.068;
        vec3 pos = position + aTangent * ((cycle - aProgress) * 0.48 + drift);

        float endFade = smoothstep(0.0, 0.16, aProgress) * (1.0 - smoothstep(0.84, 1.0, aProgress));
        float packet = pow(0.5 + 0.5 * sin((aProgress - uTime * aSpeed * 1.05 + aSeed * 6.283) * 6.283), 3.6);

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        vec4 clipPos = projectionMatrix * mvPosition;
        float ndcX = clipPos.x / max(clipPos.w, 0.001);
        float ndcY = clipPos.y / max(clipPos.w, 0.001);

        // Strong spatial attenuation over left text/CTA column (desktop) & top/bottom poster bands (mobile)
        float desktopMask = mix(0.10, 1.0, smoothstep(-0.68, 0.08, ndcX));
        float portraitMask = mix(0.18, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
        float textMask = mix(desktopMask, portraitMask, uIsPortraitMask);

        vPulse = packet;
        vAlpha = endFade * (0.20 + packet * 0.96) * textMask;

        gl_Position = clipPos;
        gl_PointSize = clamp((12.5 * aSize * (0.64 + packet * 0.85) * uPixelRatio) / max(-mvPosition.z, 1.4), 2.0, 11.8);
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
        float core = exp(-d * 6.8);
        float halo = exp(-d * 3.4) * 0.32;
        vec3 gold = mix(vec3(0.86, 0.56, 0.12), vec3(0.96, 0.64, 0.15), uIsMobile);
        vec3 ivory = vec3(1.24, 1.12, 0.92);
        vec3 col = mix(gold, ivory, smoothstep(0.35, 1.0, vPulse));

        gl_FragColor = vec4(col * (0.95 + vPulse * 1.15) * uExposure, clamp((core + halo) * edgeAA * vAlpha, 0.0, 0.92));
      }
    `,
  }) as FlowingCurrentParticleShader;
}

export type FlowingCurrentThreadShader = THREE.ShaderMaterial & {
  uniforms: {
    uTime: THREE.IUniform<number>;
    uExposure: THREE.IUniform<number>;
    uIsMobile: THREE.IUniform<number>;
    uIsPortraitMask: THREE.IUniform<number>;
  };
};

export function createFlowingCurrentThreadMaterial(): FlowingCurrentThreadShader {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uTime: { value: 0 },
      uExposure: { value: 1.0 },
      uIsMobile: { value: 0.0 },
      uIsPortraitMask: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      attribute float aProgress;
      attribute float aSeed;
      attribute float aWeight;

      uniform float uIsPortraitMask;

      varying float vProgress;
      varying float vSeed;
      varying float vWeight;
      varying float vTextMask;

      void main() {
        vProgress = aProgress;
        vSeed = aSeed;
        vWeight = aWeight;
        vec4 clipPos = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        float ndcX = clipPos.x / max(clipPos.w, 0.001);
        float ndcY = clipPos.y / max(clipPos.w, 0.001);
        float desktopMask = mix(0.11, 1.0, smoothstep(-0.72, 0.10, ndcX));
        float portraitMask = mix(0.18, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
        vTextMask = mix(desktopMask, portraitMask, uIsPortraitMask);
        gl_Position = clipPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uExposure;
      uniform float uIsMobile;

      varying float vProgress;
      varying float vSeed;
      varying float vWeight;
      varying float vTextMask;

      void main() {
        float endFade = smoothstep(0.0, 0.14, vProgress) * (1.0 - smoothstep(0.84, 1.0, vProgress));
        float phase = fract(vProgress - uTime * (0.15 + vSeed * 0.12) + vSeed * 3.1);
        float pulse = pow(smoothstep(0.74, 0.97, phase), 2.8) * (1.0 - smoothstep(0.97, 1.0, phase));

        // Clear primary/secondary ribbon hierarchy: vWeight >= 0.78 primary streams vs subtle filigree secondary strands
        float isPrimary = smoothstep(0.68, 0.96, vWeight);
        float tierWeight = mix(0.26, 1.0, isPrimary);

        vec3 crimson = vec3(0.56, 0.07, 0.16);
        vec3 gold = mix(vec3(0.88, 0.58, 0.14), vec3(0.98, 0.66, 0.16), uIsMobile);
        vec3 ivory = vec3(1.26, 1.12, 0.88);

        vec3 col = mix(crimson, gold, 0.48 + isPrimary * 0.45);
        col = mix(col, ivory, pulse * (0.68 + isPrimary * 0.32));

        float alpha = endFade * (0.068 + pulse * 0.42) * tierWeight * vTextMask;
        gl_FragColor = vec4(col * (0.86 + pulse * 1.62) * uExposure, clamp(alpha, 0.0, 0.78));
      }
    `,
  }) as FlowingCurrentThreadShader;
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
 * Layer 6 — Full-Screen Evolving Deep Crimson, Burgundy & Obsidian Atmosphere (~30s cycle).
 */
export function createDeepAtmosphereMaterial(): DeepAtmosphereShader {
  return new THREE.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      uTime: { value: 0 },
      uAspect: { value: 1.77 },
      uBrainScreenUv: { value: new THREE.Vector2(0.7, 0.5) },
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
        float a = hash21(i);
        float b = hash21(i + vec2(1.0, 0.0));
        float c = hash21(i + vec2(0.0, 1.0));
        float d = hash21(i + vec2(1.0, 1.0));
        return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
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

        // Slow evolving deep atmospheric drift across the entire screen
        float n1 = fbm(aspectUv * 1.45 + vec2(uTime * 0.018, -uTime * 0.012));
        float n2 = fbm(aspectUv * 2.6 - vec2(uTime * 0.014, uTime * 0.016) + n1 * 0.65);

        float distBrain = length(aspectUv - brainAspect);
        float brainAura = exp(-distBrain * distBrain * mix(2.4, 1.95, uIsMobile));
        float outerScatter = exp(-distBrain * 1.15) * (0.45 + 0.55 * n2);

        // Subtle pointer atmospheric warmth
        vec2 ptrUv = uPointerNdc * 0.5 + 0.5;
        float ptrDist = length(aspectUv - vec2((ptrUv.x - 0.5) * uAspect, ptrUv.y - 0.5));
        float ptrGlow = exp(-ptrDist * ptrDist * 4.5) * 0.14;

        // Desktop & landscape: keep left typography zone deeper obsidian; Portrait: symmetrical middle glow
        float desktopDim = mix(0.28, 1.0, smoothstep(0.14, 0.62, uv.x));
        float mobileBand = smoothstep(0.0, 0.26, uv.y) * smoothstep(1.0, 0.72, uv.y);
        float portraitDim = mix(0.48, 1.0, mobileBand);
        float textDim = mix(desktopDim, portraitDim, uIsPortraitMask);

        vec3 obsidian = vec3(0.0032, 0.0015, 0.0019);
        vec3 deepBurgundy = vec3(0.0110, 0.0022, 0.0048);
        vec3 imperialCrimson = vec3(0.062, 0.0046, 0.0145);
        vec3 warmGoldHint = vec3(0.028, 0.013, 0.003);

        vec3 color = obsidian;
        color += deepBurgundy * (0.42 + n1 * 0.90) * (0.36 + 0.64 * textDim);
        color += imperialCrimson * (brainAura * mix(1.05, 2.05, uIsMobile) + outerScatter * mix(0.32, 0.64, uIsMobile) * textDim + ptrGlow);
        color += warmGoldHint * pow(brainAura, 2.2) * mix(0.42, 1.05, uIsMobile);

        // Gentle edge vignette keeping corners rich Obsidian
        float edgeVignette = smoothstep(1.45, 0.25, length((uv - 0.5) * vec2(1.15, 1.2)));
        color = mix(obsidian, color, 0.38 + 0.62 * edgeVignette);

        gl_FragColor = vec4(color, 1.0);
      }
    `,
  }) as DeepAtmosphereShader;
}

/**
 * Pure depth-only cortical occluder (ZERO visible biological tissue).
 * Writes strictly to depth buffer (colorWrite: false) so front-hemisphere optical
 * filaments cleanly occlude rear tangles while interior volumetric data particles glow through.
 */
export function createCorticalShellMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    colorWrite: false,
    transparent: false,
    depthWrite: true,
    polygonOffset: true,
    polygonOffsetFactor: 4,
    polygonOffsetUnits: 4,
    side: THREE.FrontSide,
    uniforms: {},
    vertexShader: /* glsl */ `
      void main() {
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      void main() {
        gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);
      }
    `,
  });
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
      uniform float uIsMobile;
      varying vec2 vUv;
      void main() {
        vec2 p = (vUv - vec2(0.5)) * 2.0;
        float r = length(p);
        if (r > 1.0) discard;

        float falloff = pow(1.0 - r, mix(2.45, 2.0, uIsMobile));
        vec3 deepCrimson = vec3(0.24, 0.022, 0.058) * mix(1.0, 1.65, uIsMobile);
        vec3 warmBurgundy = vec3(0.10, 0.012, 0.028) * mix(1.0, 1.5, uIsMobile);
        vec3 goldHint = vec3(0.18, 0.095, 0.024) * mix(1.0, 1.75, uIsMobile);

        vec3 col = mix(warmBurgundy, deepCrimson, smoothstep(0.15, 0.65, 1.0 - r));
        col += goldHint * pow(max(0.0, 1.0 - r * 1.55), 2.4);

        gl_FragColor = vec4(col, falloff * mix(0.44, 0.72, uIsMobile));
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
        pos.y += sin(uTime * 0.20 + aSeed * 12.0) * 0.18;
        pos.x += cos(uTime * 0.15 + aSeed * 9.0) * 0.14;
        pos.xy += uParallax * aDepth;

        vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
        float dist = -mvPosition.z;
        vec4 clipPos = projectionMatrix * mvPosition;
        float ndcX = clipPos.x / max(clipPos.w, 0.001);
        float ndcY = clipPos.y / max(clipPos.w, 0.001);

        // Desktop & landscape: keep left typography readable; Portrait: protect upper branding & lower event info symmetrically
        float desktopMask = mix(0.22, 1.0, smoothstep(-0.7, 0.1, ndcX));
        float mobileMask = mix(0.28, 1.0, smoothstep(-0.84, -0.24, ndcY) * smoothstep(0.88, 0.24, ndcY));
        float textMask = mix(desktopMask, mobileMask, uIsPortraitMask);
        vAlpha = smoothstep(18.5, 3.0, dist) * 0.42 * textMask * uAlphaScale;

        gl_Position = clipPos;
        float basePt = mix(8.5, 16.0, uBokehSoftness);
        gl_PointSize = clamp((basePt * (0.45 + aSeed * 0.85) * uPixelRatio) / max(dist, 1.2), 1.0, 14.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vAlpha;
      varying float vTint;
      varying float vBokeh;

      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float glow = exp(-d * mix(6.8, 3.8, vBokeh));
        vec3 gold = vec3(0.90, 0.74, 0.28);
        vec3 crimson = vec3(0.76, 0.14, 0.26);
        vec3 col = mix(gold, crimson, vTint);
        gl_FragColor = vec4(col, glow * vAlpha);
      }
    `,
  }) as AtmosphericDustShader;
}
