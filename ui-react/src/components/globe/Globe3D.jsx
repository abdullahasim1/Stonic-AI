import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Sphere } from '@react-three/drei';
import * as THREE from 'three';

function WireframeGlobe() {
  const globeRef = useRef();
  const ringsRef = useRef();
  useFrame(({ clock }) => {
    if (globeRef.current) globeRef.current.rotation.y += 0.003;
    if (ringsRef.current) ringsRef.current.rotation.z = Math.sin(clock.elapsedTime * 0.3) * 0.1;
  });

  const points = useMemo(() => {
    const pts = [];
    const locations = [
      { lat: 40.7, lon: -74 }, { lat: 51.5, lon: -0.1 }, { lat: 35.7, lon: 139.7 },
      { lat: -33.9, lon: 151.2 }, { lat: 48.9, lon: 2.35 }, { lat: 1.35, lon: 103.8 },
      { lat: 55.75, lon: 37.6 }, { lat: 39.9, lon: 116.4 }, { lat: 28.6, lon: 77.2 },
      { lat: -23.5, lon: -46.6 }, { lat: 35.7, lon: 51.4 }, { lat: 25.2, lon: 55.3 },
    ];
    locations.forEach(loc => {
      const phi = (90 - loc.lat) * (Math.PI / 180);
      const theta = (loc.lon + 180) * (Math.PI / 180);
      pts.push(new THREE.Vector3(
        -2.2 * Math.sin(phi) * Math.cos(theta),
        2.2 * Math.cos(phi),
        2.2 * Math.sin(phi) * Math.sin(theta)
      ));
    });
    return pts;
  }, []);

  return (
    <group ref={globeRef}>
      {/* Main wireframe sphere */}
      <Sphere args={[2, 32, 32]} wireframe>
        <meshBasicMaterial color="#22d3ee" wireframe opacity={0.12} transparent />
      </Sphere>

      {/* Inner glow */}
      <Sphere args={[2, 32, 32]}>
        <meshBasicMaterial color="#06b6d4" opacity={0.02} transparent side={THREE.BackSide} />
      </Sphere>

      {/* Outer atmosphere */}
      <Sphere args={[2.15, 32, 32]}>
        <meshBasicMaterial color="#22d3ee" opacity={0.04} transparent side={THREE.BackSide} />
      </Sphere>

      {/* Latitude rings */}
      <group ref={ringsRef}>
        {[0.5, 1.0, 1.5].map((y, i) => (
          <mesh key={i} position={[0, y - 1, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <ringGeometry args={[Math.sqrt(4 - (y - 1) ** 2) - 0.02, Math.sqrt(4 - (y - 1) ** 2) + 0.02, 64]} />
            <meshBasicMaterial color="#22d3ee" opacity={0.08} transparent side={THREE.DoubleSide} />
          </mesh>
        ))}
      </group>

      {/* Location dots with glow */}
      {points.map((pos, i) => (
        <group key={i} position={pos}>
          <mesh>
            <sphereGeometry args={[0.035, 8, 8]} />
            <meshBasicMaterial color="#22d3ee" />
          </mesh>
          <mesh>
            <sphereGeometry args={[0.07, 8, 8]} />
            <meshBasicMaterial color="#22d3ee" opacity={0.25} transparent />
          </mesh>
          <mesh>
            <sphereGeometry args={[0.12, 8, 8]} />
            <meshBasicMaterial color="#22d3ee" opacity={0.08} transparent />
          </mesh>
        </group>
      ))}

      {/* Connection lines between points */}
      {points.slice(0, 6).map((start, i) => {
        const end = points[(i + 1) % points.length];
        const mid = new THREE.Vector3().addVectors(start, end).multiplyScalar(0.5);
        mid.normalize().multiplyScalar(2.8);
        const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
        const linePoints = curve.getPoints(30);
        const lineGeo = new THREE.BufferGeometry().setFromPoints(linePoints);
        return (
          <line key={`line-${i}`} geometry={lineGeo}>
            <lineBasicMaterial color="#22d3ee" opacity={0.12} transparent />
          </line>
        );
      })}
    </group>
  );
}

function FloatingParticles() {
  const particlesRef = useRef();
  const count = 200;

  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 10;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 10;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 10;
    }
    return pos;
  }, []);

  useFrame(({ clock }) => {
    if (particlesRef.current) {
      particlesRef.current.rotation.y = clock.elapsedTime * 0.02;
      particlesRef.current.rotation.x = Math.sin(clock.elapsedTime * 0.01) * 0.1;
    }
  });

  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial color="#22d3ee" size={0.015} transparent opacity={0.4} sizeAttenuation />
    </points>
  );
}

export default function Globe3D({ className = '' }) {
  return (
    <div className={`w-full h-full bg-transparent rounded-xl overflow-hidden ${className}`}>
      <Canvas camera={{ position: [0, 0, 5.5], fov: 45 }}>
        <ambientLight intensity={0.3} />
        <FloatingParticles />
        <WireframeGlobe />
        <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.5} />
      </Canvas>
    </div>
  );
}
