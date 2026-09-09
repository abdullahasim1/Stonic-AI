// =========================================================
// ARC REACTOR 3D - Jarvis-Style Centerpiece
// Three.js powered 3D reactor with emotion-reactive glow
// =========================================================

class ArcReactor {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) {
      console.error('Arc Reactor container not found:', containerId);
      return;
    }
    
    this.width = this.container.clientWidth || 300;
    this.height = this.container.clientHeight || 300;
    this.currentEmotion = 'calm';
    this.rotationSpeed = 0.005;
    this.pulseSpeed = 0.02;
    this.time = 0;
    
    // Emotion colors
    this.emotionColors = {
      calm: { primary: 0x00f0ff, glow: 0x00f0ff, intensity: 0.6 },
      happy: { primary: 0x00ff88, glow: 0x00ff88, intensity: 0.8 },
      excited: { primary: 0xffaa00, glow: 0xffaa00, intensity: 1.0 },
      sad: { primary: 0x6366f1, glow: 0x6366f1, intensity: 0.4 },
      angry: { primary: 0xff4444, glow: 0xff4444, intensity: 0.9 },
      empathetic: { primary: 0xff69b4, glow: 0xff69b4, intensity: 0.7 },
      stressed: { primary: 0xff8c00, glow: 0xff8c00, intensity: 0.5 },
      curious: { primary: 0x9370db, glow: 0x9370db, intensity: 0.6 },
      playful: { primary: 0x00ff88, glow: 0x00ff88, intensity: 0.75 }
    };
    
    this.init();
  }
  
  init() {
    // Scene setup
    this.scene = new THREE.Scene();
    
    // Camera
    this.camera = new THREE.PerspectiveCamera(60, this.width / this.height, 0.1, 1000);
    this.camera.position.z = 4;
    
    // Renderer with transparency
    this.renderer = new THREE.WebGLRenderer({ 
      alpha: true, 
      antialias: true,
      powerPreference: "high-performance"
    });
    this.renderer.setSize(this.width, this.height);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearColor(0x000000, 0);
    this.container.appendChild(this.renderer.domElement);
    
    // Create reactor components
    this.createReactorCore();
    this.createInnerRing();
    this.createOuterRings();
    this.createParticles();
    this.createLights();
    
    // Start animation
    this.animate();
    
    // Handle resize
    window.addEventListener('resize', () => this.onResize());
    
    console.log('Arc Reactor initialized!');
  }
  
  createReactorCore() {
    // Central sphere (core)
    const coreGeometry = new THREE.SphereGeometry(0.4, 32, 32);
    const coreMaterial = new THREE.MeshPhongMaterial({
      color: 0x00f0ff,
      emissive: 0x00f0ff,
      emissiveIntensity: 0.8,
      transparent: true,
      opacity: 0.9,
      shininess: 100
    });
    
    this.core = new THREE.Mesh(coreGeometry, coreMaterial);
    this.scene.add(this.core);
    
    // Core glow sprite
    const spriteMaterial = new THREE.SpriteMaterial({
      color: 0x00f0ff,
      transparent: true,
      opacity: 0.5,
      blending: THREE.AdditiveBlending
    });
    
    this.coreGlow = new THREE.Sprite(spriteMaterial);
    this.coreGlow.scale.set(1.5, 1.5, 1);
    this.scene.add(this.coreGlow);
  }
  
  createInnerRing() {
    // Inner torus ring
    const innerGeometry = new THREE.TorusGeometry(0.7, 0.08, 16, 100);
    const innerMaterial = new THREE.MeshPhongMaterial({
      color: 0x00f0ff,
      emissive: 0x00f0ff,
      emissiveIntensity: 0.6,
      transparent: true,
      opacity: 0.8
    });
    
    this.innerRing = new THREE.Mesh(innerGeometry, innerMaterial);
    this.innerRing.rotation.x = Math.PI / 2;
    this.scene.add(this.innerRing);
    
    // Inner ring glow
    const glowGeometry = new THREE.TorusGeometry(0.7, 0.12, 16, 100);
    const glowMaterial = new THREE.MeshBasicMaterial({
      color: 0x00f0ff,
      transparent: true,
      opacity: 0.3,
      blending: THREE.AdditiveBlending
    });
    
    this.innerGlow = new THREE.Mesh(glowGeometry, glowMaterial);
    this.innerGlow.rotation.x = Math.PI / 2;
    this.scene.add(this.innerGlow);
  }
  
  createOuterRings() {
    this.outerRings = [];
    
    // Multiple outer rings with different angles
    const ringConfigs = [
      { radius: 1.0, tube: 0.04, color: 0x00f0ff, opacity: 0.6, rotationX: 1.2, rotationZ: 0.3 },
      { radius: 1.2, tube: 0.03, color: 0x6366f1, opacity: 0.5, rotationX: 0.8, rotationZ: 0.5 },
      { radius: 1.4, tube: 0.025, color: 0x10b981, opacity: 0.4, rotationX: 1.5, rotationZ: 0.7 }
    ];
    
    ringConfigs.forEach((config, index) => {
      // Main ring
      const ringGeometry = new THREE.TorusGeometry(config.radius, config.tube, 16, 100);
      const ringMaterial = new THREE.MeshPhongMaterial({
        color: config.color,
        emissive: config.color,
        emissiveIntensity: 0.5,
        transparent: true,
        opacity: config.opacity
      });
      
      const ring = new THREE.Mesh(ringGeometry, ringMaterial);
      ring.rotation.x = config.rotationX;
      ring.rotation.z = config.rotationZ;
      
      this.outerRings.push({
        mesh: ring,
        speed: 0.01 * (index + 1),
        direction: index % 2 === 0 ? 1 : -1
      });
      
      this.scene.add(ring);
    });
  }
  
  createParticles() {
    // Particle system around reactor
    const particleCount = 150;
    const positions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);
    const sizes = new Float32Array(particleCount);
    
    for (let i = 0; i < particleCount; i++) {
      // Random position in sphere
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      const r = 1.5 + Math.random() * 1.5;
      
      positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      positions[i * 3 + 2] = r * Math.cos(phi);
      
      // Cyan color with variation
      colors[i * 3] = 0;
      colors[i * 3 + 1] = 0.9 + Math.random() * 0.1;
      colors[i * 3 + 2] = 1;
      
      sizes[i] = Math.random() * 3 + 1;
    }
    
    const particleGeometry = new THREE.BufferGeometry();
    particleGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    particleGeometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    particleGeometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1));
    
    const particleMaterial = new THREE.PointsMaterial({
      size: 0.05,
      vertexColors: true,
      transparent: true,
      opacity: 0.8,
      blending: THREE.AdditiveBlending
    });
    
    this.particles = new THREE.Points(particleGeometry, particleMaterial);
    this.scene.add(this.particles);
  }
  
  createLights() {
    // Ambient light
    const ambientLight = new THREE.AmbientLight(0x404040, 0.5);
    this.scene.add(ambientLight);
    
    // Main point light (reactor glow)
    this.mainLight = new THREE.PointLight(0x00f0ff, 2, 100);
    this.mainLight.position.set(0, 0, 0);
    this.scene.add(this.mainLight);
    
    // Secondary lights for depth
    const light2 = new THREE.PointLight(0x6366f1, 1, 50);
    light2.position.set(2, 2, 2);
    this.scene.add(light2);
    
    const light3 = new THREE.PointLight(0x10b981, 0.5, 50);
    light3.position.set(-2, -2, 2);
    this.scene.add(light3);
  }
  
  setEmotion(emotion) {
    if (!this.emotionColors[emotion]) return;
    
    this.currentEmotion = emotion;
    const colors = this.emotionColors[emotion];
    
    // Animate color transition
    this.animateColorTransition(colors);
  }
  
  animateColorTransition(targetColors) {
    const duration = 1000;
    const startTime = Date.now();
    
    const animate = () => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(elapsed / duration, 1);
      
      // Update core color
      this.core.material.emissive.setHex(targetColors.primary);
      this.core.material.emissiveIntensity = targetColors.intensity;
      
      // Update core glow
      this.coreGlow.material.color.setHex(targetColors.glow);
      
      // Update inner ring
      this.innerRing.material.emissive.setHex(targetColors.primary);
      this.innerGlow.material.color.setHex(targetColors.glow);
      
      // Update main light
      this.mainLight.color.setHex(targetColors.primary);
      this.mainLight.intensity = targetColors.intensity * 2;
      
      // Update outer rings
      this.outerRings.forEach(ring => {
        ring.mesh.material.emissive.setHex(targetColors.primary);
      });
      
      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };
    
    animate();
  }
  
  animate() {
    requestAnimationFrame(() => this.animate());
    
    this.time += this.pulseSpeed;
    
    // Rotate core
    this.core.rotation.y += this.rotationSpeed;
    this.core.rotation.z += this.rotationSpeed * 0.5;
    
    // Rotate inner ring
    this.innerRing.rotation.z += this.rotationSpeed * 2;
    this.innerGlow.rotation.z += this.rotationSpeed * 2;
    
    // Rotate outer rings
    this.outerRings.forEach(ring => {
      ring.mesh.rotation.z += ring.speed * ring.direction;
    });
    
    // Rotate particles
    if (this.particles) {
      this.particles.rotation.y += this.rotationSpeed * 0.3;
      this.particles.rotation.x += this.rotationSpeed * 0.2;
    }
    
    // Pulse effect
    const pulse = Math.sin(this.time) * 0.1 + 1;
    this.core.scale.set(pulse, pulse, pulse);
    this.coreGlow.scale.set(1.5 * pulse, 1.5 * pulse, 1);
    
    // Inner ring pulse
    const innerPulse = Math.sin(this.time * 1.5) * 0.05 + 1;
    this.innerRing.scale.set(innerPulse, innerPulse, innerPulse);
    
    // Light intensity pulse
    this.mainLight.intensity = 2 + Math.sin(this.time) * 0.5;
    
    // Render
    this.renderer.render(this.scene, this.camera);
  }
  
  onResize() {
    if (!this.container) return;
    
    this.width = this.container.clientWidth;
    this.height = this.container.clientHeight;
    
    this.camera.aspect = this.width / this.height;
    this.camera.updateProjectionMatrix();
    
    this.renderer.setSize(this.width, this.height);
  }
  
  destroy() {
    // Cleanup
    this.renderer.dispose();
    this.container.removeChild(this.renderer.domElement);
  }
}

// Export for use
window.ArcReactor = ArcReactor;
