import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

function Particles({ active, color }) {
  const particlesRef = useRef();
  const count = 150;

  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      const r = 1.5 + Math.random() * 1.5;
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      pos[i * 3 + 2] = r * Math.cos(phi);
    }
    return pos;
  }, []);

  const sizes = useMemo(() => {
    const s = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      s[i] = Math.random() * 0.03 + 0.01;
    }
    return s;
  }, []);

  useFrame(({ clock }) => {
    if (!particlesRef.current) return;
    const t = clock.elapsedTime;
    const posAttr = particlesRef.current.geometry.attributes.position;
    const arr = posAttr.array;

    for (let i = 0; i < count; i++) {
      const i3 = i * 3;
      const speed = active ? 0.5 : 0.15;
      arr[i3 + 1] += Math.sin(t * speed + i * 0.1) * 0.002;
      arr[i3] += Math.cos(t * speed * 0.7 + i * 0.15) * 0.001;
    }
    posAttr.needsUpdate = true;

    particlesRef.current.rotation.y = t * (active ? 0.1 : 0.03);
    particlesRef.current.rotation.x = Math.sin(t * 0.05) * 0.1;
  });

  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial
        color={color}
        size={0.025}
        transparent
        opacity={active ? 0.7 : 0.3}
        sizeAttenuation
        blending={THREE.AdditiveBlending}
      />
    </points>
  );
}

function HoloRing({ active, color, radius, speed, thickness }) {
  const ringRef = useRef();
  useFrame(({ clock }) => {
    if (!ringRef.current) return;
    const t = clock.elapsedTime;
    ringRef.current.rotation.x = Math.PI / 2 + Math.sin(t * speed) * 0.2;
    ringRef.current.rotation.z = t * speed * 0.5;
    ringRef.current.material.opacity = active ? 0.3 + Math.sin(t * 2) * 0.1 : 0.08;
  });

  return (
    <mesh ref={ringRef}>
      <ringGeometry args={[radius - thickness, radius, 64]} />
      <meshBasicMaterial
        color={color}
        transparent
        opacity={0.15}
        side={THREE.DoubleSide}
        blending={THREE.AdditiveBlending}
      />
    </mesh>
  );
}

export default function VoiceParticles({ active = false, color = '#22d3ee' }) {
  return (
    <div className="absolute inset-0 pointer-events-none">
      <Canvas camera={{ position: [0, 0, 4], fov: 50 }}>
        <Particles active={active} color={color} />
        <HoloRing active={active} color={color} radius={1.2} speed={0.5} thickness={0.02} />
        <HoloRing active={active} color={color} radius={1.6} speed={0.3} thickness={0.015} />
        <HoloRing active={active} color={color} radius={2.0} speed={0.2} thickness={0.01} />
      </Canvas>
    </div>
  );
}
