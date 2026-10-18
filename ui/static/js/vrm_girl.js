/* ============================================================================
 * STONIC VRM Girl — real-time 3D holographic companion (Joi-style)
 * ----------------------------------------------------------------------------
 * three.js + @pixiv/three-vrm via importmap (see dashboard.html <head>).
 * Backend untouched. All avatar state is local to this module.
 *
 * MODEL SOURCING (binaries can't ride our git tooling as raw files, by design):
 *   1. window.STONIC_VRM_URL (explicit override, set before this script loads)
 *   2. Local override:  /static/models/stonic.vrm   (drop your own file here)
 *   3. Bundled default: /static/models/stonic.vrm.b64.part<N> — the Alicia VRM
 *      shipped INSIDE the repo as base64 text chunks (same-origin fetch, so no
 *      CORS/CSP/network failures possible after `git pull`)
 *   4. CDN last resort: Alicia (vrm-c/UniVRM test model, VRM 0.x) via jsDelivr/raw
 *   5. If everything fails -> graceful fallback panel (no crash, no blank hole)
 * Make your own girl free in VRoid Studio -> export .vrm -> drop it at (2).
 * ========================================================================== */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';

const MOUNT_ID = 'three-container';
const STATUS_ID = 'core-status';

const DEFAULT_VRM_URLS = [
  'https://cdn.jsdelivr.net/gh/vrm-c/UniVRM@master/Tests/Models/Alicia_vrm-0.51/AliciaSolid_vrm-0.51.vrm',
  'https://raw.githubusercontent.com/vrm-c/UniVRM/master/Tests/Models/Alicia_vrm-0.51/AliciaSolid_vrm-0.51.vrm',
];
const LOCAL_VRM = '/static/models/stonic.vrm';

const REDUCED = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function setStatus(text) {
  const el = document.getElementById(STATUS_ID);
  if (el) el.textContent = text;
}

/* ---------- voice amplitude (existing TTS analyser hook) ---------- */
function voiceLevel() {
  try {
    const v = window.__stonicVoice;
    if (v && typeof v.level === 'function') return Math.max(0, Math.min(1, v.level()));
  } catch (e) { /* noop */ }
  return 0;
}

/* ---------- model candidate list ---------- */
async function resolveModelUrls() {
  const urls = [];
  if (window.STONIC_VRM_URL) urls.push(window.STONIC_VRM_URL);
  try {
    const probe = await fetch(LOCAL_VRM, { method: 'HEAD' });
    if (probe.ok) urls.push(LOCAL_VRM);
  } catch (e) { /* no local model — fine */ }
  urls.push(...DEFAULT_VRM_URLS);
  return urls;
}

/* ---------- bundled base64 model (shipped in-repo, same-origin) ---------- */
const BUNDLED_PREFIX = '/static/models/stonic.vrm.b64.part';
const BUNDLED_MAX_PARTS = 24;

async function loadBundledVrm(loader) {
  // Collect text chunks until the first 404 — self-maintaining if parts change.
  const chunks = [];
  for (let i = 1; i <= BUNDLED_MAX_PARTS; i++) {
    let resp;
    try {
      resp = await fetch(BUNDLED_PREFIX + i, { cache: 'force-cache' });
    } catch (e) {
      break; // network-level failure — treat as end of parts
    }
    if (!resp.ok) break;
    chunks.push(await resp.text());
  }
  if (chunks.length === 0) throw new Error('no bundled model parts found');
  const b64 = chunks.join('').replace(/\s+/g, '');
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  // GLB binary -> same parser pipeline as loadAsync (VRMLoaderPlugin applies)
  return loader.parseAsync(bytes.buffer, '');
}

function showFallback(container, reason) {
  setStatus('VRM_OFFLINE');
  const div = document.createElement('div');
  div.className = 'vrm-fallback';
  div.innerHTML =
    '<div class="vrm-fallback-title">3D AVATAR OFFLINE</div>' +
    '<div class="vrm-fallback-sub">' + reason + '</div>' +
    '<div class="vrm-fallback-hint">Make your own girl free in <b>VRoid Studio</b>, ' +
    'export as <b>.vrm</b>, and drop the file at<br><code>ui/static/models/stonic.vrm</code> — ' +
    'she appears here on next load.</div>';
  container.appendChild(div);
}

/* ============================ main ============================ */
(async function initVrmGirl() {
  const container = document.getElementById(MOUNT_ID);
  if (!container) return;

  // --- renderer / scene / camera ---
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.domElement.className = 'vrm-canvas';
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 30);
  camera.position.set(0, 1.32, 2.7);
  camera.lookAt(0, 1.08, 0);

  // --- holographic lighting: cool key + cyan rim + violet fill ---
  scene.add(new THREE.HemisphereLight(0x9fd8ff, 0x0a0a18, 0.55));
  const rim = new THREE.DirectionalLight(0x00f3ff, 1.6);
  rim.position.set(-2.2, 2.4, -2.2);
  scene.add(rim);
  const fill = new THREE.PointLight(0x8b5cf6, 8, 12);
  fill.position.set(1.8, 1.6, 2.2);
  scene.add(fill);
  const front = new THREE.DirectionalLight(0xffffff, 0.55);
  front.position.set(0.6, 1.6, 3.2);
  scene.add(front);

  // --- soft ground glow (hologram projector feel) ---
  const glowTex = (() => {
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d');
    const grad = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    grad.addColorStop(0, 'rgba(0,240,255,0.55)');
    grad.addColorStop(0.5, 'rgba(80,120,255,0.18)');
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, 128, 128);
    const t = new THREE.CanvasTexture(c);
    return t;
  })();
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(3.2, 3.2),
    new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = 0.001;
  scene.add(ground);

  // --- floating dust motes ---
  const DUST = 140;
  const dustGeo = new THREE.BufferGeometry();
  const dustPos = new Float32Array(DUST * 3);
  const dustSeed = new Float32Array(DUST);
  for (let i = 0; i < DUST; i++) {
    dustPos[i * 3] = (Math.random() - 0.5) * 4;
    dustPos[i * 3 + 1] = Math.random() * 2.4;
    dustPos[i * 3 + 2] = (Math.random() - 0.5) * 2.5;
    dustSeed[i] = Math.random() * Math.PI * 2;
  }
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({
    color: 0x66d9ff, size: 0.02, transparent: true, opacity: 0.55,
    blending: THREE.AdditiveBlending, depthWrite: false, sizeAttenuation: true,
  }));
  scene.add(dust);

  function resize() {
    const w = container.clientWidth || 300;
    const h = container.clientHeight || 300;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  new ResizeObserver(resize).observe(container);
  window.addEventListener('resize', resize);

  // --- load the VRM (resilient chain) ---
  const loader = new GLTFLoader();
  loader.register((parser) => new VRMLoaderPlugin(parser));
  let vrm = null;
  let lastError = 'model unreachable';

  async function vrmFromGltf(gltf) {
    VRMUtils.removeUnnecessaryVertices(gltf.scene);
    return gltf.userData.vrm;
  }
  function errMsg(e) {
    return (e && e.message) ? String(e.message).slice(0, 90) : 'load failed';
  }

  // 1) explicit override + personal local file (his own VRoid drop always wins)
  for (const url of await resolveModelUrls()) {
    if (DEFAULT_VRM_URLS.includes(url)) continue; // CDN is last resort (step 3)
    try {
      vrm = await vrmFromGltf(await loader.loadAsync(url));
      break;
    } catch (e) { lastError = errMsg(e); }
  }
  // 2) bundled in-repo base64 model — same-origin fetch, so no CORS/CSP/DNS
  //    failure mode is possible after `git pull`; this is the normal path now
  if (!vrm) {
    try {
      vrm = await vrmFromGltf(await loadBundledVrm(loader));
    } catch (e) { lastError = 'bundled model: ' + errMsg(e); }
  }
  // 3) CDN last resort
  if (!vrm) {
    for (const url of DEFAULT_VRM_URLS) {
      try {
        vrm = await vrmFromGltf(await loader.loadAsync(url));
        break;
      } catch (e) { lastError = errMsg(e); }
    }
  }
  if (!vrm) {
    showFallback(container, 'Could not load a VRM model (' + lastError + ').');
    return;
  }
  scene.add(vrm.scene);
  setStatus('STONIC_ONLINE');

  const humanoid = vrm.humanoid;
  const expr = vrm.expressionManager;
  const head = humanoid ? humanoid.getNormalizedBoneNode('head') : null;
  const chest = humanoid ? humanoid.getNormalizedBoneNode('chest') : null;

  // --- pointer look-at (clamped, buttery) ---
  const pointer = { x: 0, y: 0, active: false };
  const lookTarget = new THREE.Quaternion();
  const lookEuler = new THREE.Euler(0, 0, 0, 'YXZ');
  const headQuat = new THREE.Quaternion();
  container.addEventListener('pointermove', (e) => {
    const r = container.getBoundingClientRect();
    pointer.x = ((e.clientX - r.left) / r.width) * 2 - 1;
    pointer.y = -(((e.clientY - r.top) / r.height) * 2 - 1);
    pointer.active = true;
  });
  container.addEventListener('pointerleave', () => { pointer.active = false; });

  // --- blink state ---
  let nextBlink = 2.5 + Math.random() * 2;
  let blinkT = -1; // -1 = not blinking

  // --- lip-sync smoothing (fast attack, slow release) ---
  let mouth = 0;

  const clock = new THREE.Clock();
  let elapsed = 0;

  function frame() {
    requestAnimationFrame(frame);
    if (document.hidden) return;
    const dt = Math.min(clock.getDelta(), 0.05);
    elapsed += dt;
    const t = elapsed;

    const level = voiceLevel();

    // breathing: chest swell + gentle bob
    if (!REDUCED && chest) {
      chest.rotation.x = Math.sin(t * 1.5) * 0.035;
      chest.rotation.y = Math.sin(t * 0.6) * 0.02;
    }
    if (!REDUCED) vrm.scene.position.y = Math.sin(t * 1.5) * 0.012;

    // blink every ~3-6s (120ms close)
    if (expr) {
      nextBlink -= dt;
      if (nextBlink <= 0 && blinkT < 0) blinkT = 0;
      if (blinkT >= 0) {
        blinkT += dt;
        const p = blinkT / 0.12;
        if (p >= 1) { expr.setValue('blink', 0); blinkT = -1; nextBlink = 2.8 + Math.random() * 3.2; }
        else expr.setValue('blink', Math.sin(p * Math.PI));
      }
    }

    // look-at: head slerps toward pointer, clamped
    if (head && !REDUCED) {
      const ty = pointer.active ? THREE.MathUtils.clamp(pointer.x * 0.45, -0.45, 0.45) : Math.sin(t * 0.35) * 0.12;
      const tx = pointer.active ? THREE.MathUtils.clamp(-pointer.y * 0.28, -0.28, 0.28) : Math.sin(t * 0.5) * 0.06;
      lookEuler.set(tx, ty, 0);
      lookTarget.setFromEuler(lookEuler);
      head.quaternion.slerp(lookTarget, 1 - Math.exp(-6 * dt));
    }

    // lip-sync: amplitude -> mouth (aa/oh mix)
    const target = Math.min(1, level * 1.6);
    mouth += (target - mouth) * (target > mouth ? 0.55 : 0.18);
    if (expr) {
      expr.setValue('aa', mouth * 0.9);
      expr.setValue('oh', mouth * 0.35);
    }

    // hologram shimmer: rim light breathes with voice
    rim.intensity = 1.6 + level * 1.4 + Math.sin(t * 2.2) * 0.12;
    ground.material.opacity = 0.75 + level * 0.25;

    // dust drift
    if (!REDUCED) {
      const pos = dustGeo.attributes.position.array;
      for (let i = 0; i < DUST; i++) {
        pos[i * 3 + 1] += dt * 0.05;
        pos[i * 3] += Math.sin(t * 0.7 + dustSeed[i]) * dt * 0.03;
        if (pos[i * 3 + 1] > 2.4) pos[i * 3 + 1] = 0;
      }
      dustGeo.attributes.position.needsUpdate = true;
    }

    if (vrm.update) vrm.update(dt);
    renderer.render(scene, camera);
  }

  if (REDUCED) {
    // one calm frame, no motion
    if (vrm.update) vrm.update(0.016);
    renderer.render(scene, camera);
  } else {
    frame();
  }
})().catch((e) => {
  const container = document.getElementById(MOUNT_ID);
  if (container) showFallback(container, 'Renderer failed to start.');
  const st = document.getElementById(STATUS_ID);
  if (st) st.textContent = 'VRM_ERROR';
});
