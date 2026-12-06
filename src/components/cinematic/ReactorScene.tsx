"use client";

import { useEffect, useMemo, useRef, type MutableRefObject } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer } from "@react-three/drei";
import * as THREE from "three";
import type { ReactorMotionState } from "@/components/cinematic/ReactorTypes";

interface ReactorSceneProps {
  motionRef: MutableRefObject<ReactorMotionState>;
  isMobile: boolean;
  isActive: boolean;
}

function seededNoise(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

interface ProceduralReactorProps {
  motionRef: MutableRefObject<ReactorMotionState>;
  isMobile: boolean;
}

function ProceduralReactor({ motionRef, isMobile }: ProceduralReactorProps) {
  const { camera } = useThree();
  const rootGroupRef = useRef<THREE.Group>(null);
  const outerRingRef = useRef<THREE.Group>(null);
  const midRingRef = useRef<THREE.Group>(null);
  const innerRingRef = useRef<THREE.Group>(null);
  const circuitRingRef = useRef<THREE.Group>(null);
  const coreMeshRef = useRef<THREE.Mesh>(null);
  const cageMeshRef = useRef<THREE.Mesh>(null);
  const coreLightRef = useRef<THREE.PointLight>(null);
  const rimLightRef = useRef<THREE.PointLight>(null);
  const pointsRef = useRef<THREE.Points>(null);

  const particleCount = isMobile ? 160 : 380;

  // Shared materials with explicit cleanup on unmount
  const materials = useMemo(() => {
    const goldMetal = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#D4AF37"),
      metalness: 0.9,
      roughness: 0.2,
      envMapIntensity: 2.1,
    });

    const champagneAccent = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#F5E6B8"),
      metalness: 0.94,
      roughness: 0.14,
      envMapIntensity: 2.3,
    });

    const burgundyArmor = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#33141C"),
      metalness: 0.72,
      roughness: 0.28,
      clearcoat: 0.55,
      clearcoatRoughness: 0.22,
      envMapIntensity: 1.5,
    });

    const crimsonCore = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#B81D38"),
      emissive: new THREE.Color("#9B1B30"),
      emissiveIntensity: 2.15,
      roughness: 0.16,
      metalness: 0.2,
      transmission: 0.14,
      clearcoat: 0.7,
      transparent: true,
      opacity: 0.96,
    });

    const wireframeGold = new THREE.MeshBasicMaterial({
      color: new THREE.Color("#F5E6B8"),
      wireframe: true,
      transparent: true,
      opacity: 0.28,
    });

    const particleMat = new THREE.PointsMaterial({
      size: isMobile ? 0.045 : 0.036,
      vertexColors: true,
      transparent: true,
      opacity: 0.85,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });

    return {
      goldMetal,
      champagneAccent,
      burgundyArmor,
      crimsonCore,
      wireframeGold,
      particleMat,
    };
  }, [isMobile]);

  // Precompute dispersed vs converged particle positions
  const particleData = useMemo(() => {
    const initialPositions = new Float32Array(particleCount * 3);
    const targetPositions = new Float32Array(particleCount * 3);
    const currentPositions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);

    const gold = new THREE.Color("#D4AF37");
    const champagne = new THREE.Color("#F5E6B8");
    const crimson = new THREE.Color("#9B1B30");

    for (let i = 0; i < particleCount; i++) {
      const idx = i * 3;
      const r1 = seededNoise(i * 3 + 1);
      const r2 = seededNoise(i * 3 + 2);
      const r3 = seededNoise(i * 3 + 3);

      // Dispersed obsidian nebula
      const theta0 = r1 * Math.PI * 2;
      const phi0 = Math.acos(2 * r2 - 1);
      const radius0 = 4.2 + r3 * 6.5;

      const x0 = radius0 * Math.sin(phi0) * Math.cos(theta0);
      const y0 = radius0 * Math.sin(phi0) * Math.sin(theta0);
      const z0 = (r3 - 0.5) * 6.5;

      initialPositions[idx] = x0;
      initialPositions[idx + 1] = y0;
      initialPositions[idx + 2] = z0;

      // Converged orbital neural lattice around reactor
      const angle = (i / particleCount) * Math.PI * 2 + r1 * 0.4;
      const ringRadius = 1.9 + r2 * 2.15;
      targetPositions[idx] = Math.cos(angle) * ringRadius;
      targetPositions[idx + 1] = Math.sin(angle) * ringRadius * (0.85 + r1 * 0.3);
      targetPositions[idx + 2] = (r3 - 0.5) * 1.4;

      currentPositions[idx] = x0;
      currentPositions[idx + 1] = y0;
      currentPositions[idx + 2] = z0;

      const chosen = r1 > 0.78 ? crimson : r2 > 0.45 ? champagne : gold;
      colors[idx] = chosen.r;
      colors[idx + 1] = chosen.g;
      colors[idx + 2] = chosen.b;
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute(
      "position",
      new THREE.BufferAttribute(currentPositions, 3),
    );
    geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));

    return {
      geometry,
      initialPositions,
      targetPositions,
      currentPositions,
    };
  }, [particleCount]);

  // Mechanical outer segment angles (16 precision segments)
  const outerSegments = useMemo(
    () => Array.from({ length: 16 }, (_, idx) => (idx / 16) * Math.PI * 2),
    [],
  );

  // Mid circuit nodes (8 etched nodes)
  const circuitNodes = useMemo(
    () => Array.from({ length: 8 }, (_, idx) => (idx / 8) * Math.PI * 2),
    [],
  );

  useEffect(() => {
    return () => {
      particleData.geometry.dispose();
      Object.values(materials).forEach((mat) => mat.dispose());
    };
  }, [materials, particleData]);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const t = state.clock.elapsedTime;
    const motion = motionRef.current;

    const assembly = THREE.MathUtils.clamp(motion.ringAssembly, 0, 1);
    const convergence = THREE.MathUtils.clamp(motion.particleConvergence, 0, 1);
    const gateway = THREE.MathUtils.clamp(motion.gatewayProgress, 0, 1);
    const proximity = THREE.MathUtils.clamp(motion.pointerProximity, 0, 1);

    // 1. Update neural convergence particles
    if (pointsRef.current) {
      const posAttr = particleData.geometry.getAttribute(
        "position",
      ) as THREE.BufferAttribute;
      const arr = posAttr.array as Float32Array;
      const expandGateway = 1 + gateway * 1.4;

      for (let i = 0; i < particleCount; i++) {
        const idx = i * 3;
        const ix = particleData.initialPositions[idx] ?? 0;
        const iy = particleData.initialPositions[idx + 1] ?? 0;
        const iz = particleData.initialPositions[idx + 2] ?? 0;

        const tx = (particleData.targetPositions[idx] ?? 0) * expandGateway;
        const ty = (particleData.targetPositions[idx + 1] ?? 0) * expandGateway;
        const tz = (particleData.targetPositions[idx + 2] ?? 0) - gateway * 1.2;

        arr[idx] = THREE.MathUtils.lerp(ix, tx, convergence);
        arr[idx + 1] = THREE.MathUtils.lerp(iy, ty, convergence);
        arr[idx + 2] = THREE.MathUtils.lerp(iz, tz, convergence);
      }

      posAttr.needsUpdate = true;
      pointsRef.current.rotation.z = t * 0.045;
      pointsRef.current.rotation.y = Math.sin(t * 0.18) * 0.08;
      materials.particleMat.opacity = (0.35 + convergence * 0.5) * (1 - gateway * 0.72);
    }

    // 2. Smooth pointer parallax on root group (dampened during Gateway alignment)
    if (rootGroupRef.current) {
      const parallaxFactor = (1 - gateway * 0.85) * (isMobile ? 0.03 : 0.085);
      rootGroupRef.current.rotation.y = THREE.MathUtils.damp(
        rootGroupRef.current.rotation.y,
        motion.pointerX * parallaxFactor,
        3.8,
        dt,
      );
      rootGroupRef.current.rotation.x = THREE.MathUtils.damp(
        rootGroupRef.current.rotation.x,
        -motion.pointerY * parallaxFactor,
        3.8,
        dt,
      );
    }

    // 3. Ring assembly & Gateway coaxial alignment + aperture expansion
    const ringScaleBase = THREE.MathUtils.lerp(1.75, 1, assembly);
    const gatewayAperture = 1 + gateway * 0.52;

    if (outerRingRef.current) {
      outerRingRef.current.scale.setScalar(ringScaleBase * gatewayAperture);
      const targetRotX = THREE.MathUtils.lerp(0.28, 0, gateway);
      const targetRotY = THREE.MathUtils.lerp(-0.22, 0, gateway);
      outerRingRef.current.rotation.x = THREE.MathUtils.damp(
        outerRingRef.current.rotation.x,
        targetRotX,
        4,
        dt,
      );
      outerRingRef.current.rotation.y = THREE.MathUtils.damp(
        outerRingRef.current.rotation.y,
        targetRotY,
        4,
        dt,
      );
      outerRingRef.current.rotation.z = t * 0.08;
      outerRingRef.current.position.z = -gateway * 0.6;
    }

    if (midRingRef.current) {
      midRingRef.current.scale.setScalar(ringScaleBase * (1 + gateway * 0.42));
      const targetRotX = THREE.MathUtils.lerp(-0.34, 0, gateway);
      const targetRotY = THREE.MathUtils.lerp(0.32, 0, gateway);
      midRingRef.current.rotation.x = THREE.MathUtils.damp(
        midRingRef.current.rotation.x,
        targetRotX,
        4,
        dt,
      );
      midRingRef.current.rotation.y = THREE.MathUtils.damp(
        midRingRef.current.rotation.y,
        targetRotY,
        4,
        dt,
      );
      midRingRef.current.rotation.z = -t * 0.13;
      midRingRef.current.position.z = gateway * 0.35;
    }

    if (innerRingRef.current) {
      innerRingRef.current.scale.setScalar(ringScaleBase * (1 + gateway * 0.34));
      const targetRotX = THREE.MathUtils.lerp(0.45, 0, gateway);
      innerRingRef.current.rotation.x = THREE.MathUtils.damp(
        innerRingRef.current.rotation.x,
        targetRotX,
        4,
        dt,
      );
      innerRingRef.current.rotation.z = t * 0.19;
      innerRingRef.current.position.z = gateway * 0.95;
    }

    if (circuitRingRef.current) {
      circuitRingRef.current.scale.setScalar(ringScaleBase * (1 + gateway * 0.3));
      circuitRingRef.current.rotation.z = -t * 0.06;
      circuitRingRef.current.position.z = gateway * 0.15;
    }

    // 4. Crimson core & illumination modulation
    const corePulse = 1 + Math.sin(t * 2.1) * 0.045;
    if (coreMeshRef.current) {
      const coreOpenScale =
        (0.2 + assembly * 0.8) * corePulse * (1 - gateway * 0.65);
      coreMeshRef.current.scale.setScalar(Math.max(0.05, coreOpenScale));
      coreMeshRef.current.rotation.y = t * 0.25;
      materials.crimsonCore.emissiveIntensity =
        (1.25 + proximity * 0.65 + Math.sin(t * 2.1) * 0.15) *
        (1 - gateway * 0.78);
      materials.crimsonCore.opacity = Math.max(0.08, 0.92 - gateway * 0.8);
    }

    if (cageMeshRef.current) {
      const cageScale = (0.3 + assembly * 0.7) * (1 + gateway * 0.75);
      cageMeshRef.current.scale.setScalar(cageScale);
      cageMeshRef.current.rotation.y = -t * 0.18;
      cageMeshRef.current.rotation.x = t * 0.11;
      materials.wireframeGold.opacity = Math.max(0.03, 0.28 - gateway * 0.22);
    }

    if (coreLightRef.current) {
      coreLightRef.current.intensity =
        (2.4 + proximity * 1.4) * assembly * (1 - gateway * 0.85);
    }

    if (rimLightRef.current) {
      rimLightRef.current.position.x = motion.pointerX * 2.5;
      rimLightRef.current.position.y = motion.pointerY * 2.5;
      rimLightRef.current.intensity =
        (1.5 + proximity * 1.2) * (1 - gateway * 0.82);
    }

    // 5. Camera flight through the aligned Gateway rings
    const targetCamZ = THREE.MathUtils.lerp(7.6, 1.85, gateway);
    const targetCamX = motion.pointerX * (isMobile ? 0.08 : 0.24) * (1 - gateway);
    const targetCamY = motion.pointerY * (isMobile ? 0.06 : 0.18) * (1 - gateway);

    camera.position.z = THREE.MathUtils.damp(camera.position.z, targetCamZ, 5, dt);
    camera.position.x = THREE.MathUtils.damp(camera.position.x, targetCamX, 4, dt);
    camera.position.y = THREE.MathUtils.damp(camera.position.y, targetCamY, 4, dt);
    camera.lookAt(0, 0, -2.5 * gateway);
  });

  return (
    <>
      <color attach="background" args={["#0D0809"]} />
      <fog attach="fog" args={["#0D0809", 6, 18]} />

      {/* Self-contained procedural studio reflections (zero network HDRI fetches) */}
      <Environment resolution={256} frames={1}>
        <Lightformer
          form="ring"
          intensity={2.4}
          color="#F5E6B8"
          scale={[6, 6, 1]}
          position={[0, 4, 3]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={1.9}
          color="#9B1B30"
          scale={[8, 2.5, 1]}
          position={[-4, -2, 2]}
          target={[0, 0, 0]}
        />
        <Lightformer
          form="rect"
          intensity={1.6}
          color="#D4AF37"
          scale={[5, 5, 1]}
          position={[4, 1, -2]}
          target={[0, 0, 0]}
        />
      </Environment>

      <ambientLight intensity={0.28} color="#241015" />
      <directionalLight position={[4, 5, 6]} intensity={1.15} color="#F5E6B8" />
      <directionalLight position={[-4, -3, 3]} intensity={0.75} color="#9B1B30" />
      <pointLight
        ref={coreLightRef}
        position={[0, 0, 0.4]}
        distance={9}
        decay={2}
        color="#9B1B30"
        intensity={2.4}
      />
      <pointLight
        ref={rimLightRef}
        position={[0, 0, 3.2]}
        distance={10}
        decay={2}
        color="#F5E6B8"
        intensity={1.5}
      />

      {/* Neural Convergence Particle Field */}
      <points
        ref={pointsRef}
        geometry={particleData.geometry}
        material={materials.particleMat}
      />

      {/* Procedural 3D AI Reactor Assembly */}
      <group ref={rootGroupRef}>
        {/* Central Crimson Energy Core */}
        <mesh ref={coreMeshRef} material={materials.crimsonCore}>
          <sphereGeometry args={[0.56, 36, 36]} />
        </mesh>

        {/* Faceted Gold Containment Cage */}
        <mesh ref={cageMeshRef} material={materials.wireframeGold}>
          <icosahedronGeometry args={[0.88, 1]} />
        </mesh>

        {/* Etched Circuitry Halo Ring */}
        <group ref={circuitRingRef}>
          <mesh material={materials.burgundyArmor}>
            <torusGeometry args={[1.38, 0.045, 16, 72]} />
          </mesh>
          {circuitNodes.map((angle, index) => (
            <group key={index} rotation={[0, 0, angle]}>
              <mesh
                position={[1.38, 0, 0]}
                material={materials.champagneAccent}
              >
                <boxGeometry args={[0.14, 0.04, 0.08]} />
              </mesh>
              <mesh position={[1.15, 0, 0]} material={materials.goldMetal}>
                <boxGeometry args={[0.26, 0.015, 0.03]} />
              </mesh>
            </group>
          ))}
        </group>

        {/* Inner Gyroscopic Ring */}
        <group ref={innerRingRef}>
          <mesh material={materials.goldMetal}>
            <torusGeometry args={[1.68, 0.038, 18, 84]} />
          </mesh>
          <mesh material={materials.champagneAccent} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[1.68, 0.012, 12, 84]} />
          </mesh>
        </group>

        {/* Middle Precision Gimbal Ring */}
        <group ref={midRingRef}>
          <mesh material={materials.burgundyArmor}>
            <torusGeometry args={[2.12, 0.075, 20, 96]} />
          </mesh>
          <mesh material={materials.goldMetal}>
            <torusGeometry args={[2.22, 0.018, 16, 96]} />
          </mesh>
          {circuitNodes.map((angle, index) => (
            <mesh
              key={index}
              rotation={[0, 0, angle]}
              position={[Math.cos(angle) * 2.12, Math.sin(angle) * 2.12, 0]}
              material={materials.champagneAccent}
            >
              <boxGeometry args={[0.16, 0.055, 0.12]} />
            </mesh>
          ))}
        </group>

        {/* Outer Segmented Mechanical Ring */}
        <group ref={outerRingRef}>
          <mesh material={materials.goldMetal}>
            <torusGeometry args={[2.68, 0.032, 16, 108]} />
          </mesh>
          {outerSegments.map((angle, index) => (
            <group key={index} rotation={[0, 0, angle]}>
              <mesh
                position={[2.68, 0, 0]}
                material={
                  index % 2 === 0
                    ? materials.burgundyArmor
                    : materials.goldMetal
                }
              >
                <boxGeometry args={[0.18, 0.42, 0.11]} />
              </mesh>
              <mesh
                position={[2.86, 0, 0]}
                material={materials.champagneAccent}
              >
                <boxGeometry args={[0.04, 0.22, 0.05]} />
              </mesh>
            </group>
          ))}
        </group>
      </group>
    </>
  );
}

export default function ReactorScene({
  motionRef,
  isMobile,
  isActive,
}: ReactorSceneProps) {
  return (
    <Canvas
      dpr={isMobile ? [1, 1.25] : [1, 1.75]}
      camera={{ position: [0, 0, 7.6], fov: 44, near: 0.1, far: 45 }}
      frameloop={isActive ? "always" : "demand"}
      gl={{
        antialias: true,
        powerPreference: "high-performance",
        alpha: false,
      }}
      className="h-full w-full"
    >
      <ProceduralReactor motionRef={motionRef} isMobile={isMobile} />
    </Canvas>
  );
}
