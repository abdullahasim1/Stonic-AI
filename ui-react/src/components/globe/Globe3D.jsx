import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Sphere } from '@react-three/drei';
import * as THREE from 'three';

function WireframeGlobe() {
  const globeRef = useRef();
  useFrame(() => { if (globeRef.current) globeRef.current.rotation.y += 0.002; });

  const points = useMemo(() => {
    const pts = [];
    const newsLocations = [
      { lat: 40.7, lon: -74 }, { lat: 51.5, lon: -0.1 }, { lat: 35.7, lon: 139.7 },
      { lat: -33.9, lon: 151.2 }, { lat: 48.9, lon: 2.35 }, { lat: 1.35, lon: 103.8 },
      { lat: 55.75, lon: 37.6 }, { lat: 39.9, lon: 116.4 },
    ];
    newsLocations.forEach(loc => {
      const phi = (90 - loc.lat) * (Math.PI / 180);
      const theta = (loc.lon + 180) * (Math.PI / 180);
      pts.push(new THREE.Vector3(
        -2 * Math.sin(phi) * Math.cos(theta),
        2 * Math.cos(phi),
        2 * Math.sin(phi) * Math.sin(theta)
      ));
    });
    return pts;
  }, []);

  return (
    <group ref={globeRef}>
      <Sphere args={[2, 32, 32]} wireframe>
        <meshBasicMaterial color="#6366f1" wireframe opacity={0.15} transparent />
      </Sphere>
      <Sphere args={[2, 32, 32]}>
        <meshBasicMaterial color="#6366f1" opacity={0.03} transparent side={THREE.BackSide} />
      </Sphere>
      <Sphere args={[2.05, 32, 32]}>
        <meshBasicMaterial color="#818cf8" opacity={0.05} transparent side={THREE.BackSide} />
      </Sphere>
      {points.map((pos, i) => (
        <group key={i} position={pos}>
          <mesh>
            <sphereGeometry args={[0.04, 8, 8]} />
            <meshBasicMaterial color="#6366f1" />
          </mesh>
          <mesh>
            <sphereGeometry args={[0.08, 8, 8]} />
            <meshBasicMaterial color="#6366f1" opacity={0.3} transparent />
          </mesh>
        </group>
      ))}
    </group>
  );
}

export default function Globe3D() {
  return (
    <div className="w-full h-80 bg-black rounded-xl border border-border overflow-hidden">
      <Canvas camera={{ position: [0, 0, 5], fov: 45 }}>
        <ambientLight intensity={0.5} />
        <WireframeGlobe />
        <OrbitControls enableZoom={false} enablePan={false} autoRotate={false} />
      </Canvas>
    </div>
  );
}
