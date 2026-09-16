// =========================================================
// 3D WORLD MONITOR MODULE (globe.js)
// PHOTOREALISTIC DARK EARTH AT NIGHT WITH CITY LIGHTS & CRISIS ZONES
// ENHANCED WITH DYNAMIC NEWS-BASED HOTSPOTS
// =========================================================

import { state } from "./state.js";

let globeScene, globeCamera, globeRenderer, earthMesh, atmosphereMesh;
let cyberArcsGroup, issGroup, hotspotsGroup, beaconsGroup, newsHotspotsGroup;
let isGlobeDragging = false;
let prevMouseX = 0;
let prevMouseY = 0;
let globeAnimTime = 0;

// Crisis Hotspots from User's Mockup
const CRISIS_HOTSPOTS = [
  {
    name: "Sudan Conflict Zone",
    lat: 15.5,
    lon: 30.0,
    color: 0xef4444,
    desc: "Active humanitarian & military crisis hotspot",
  },
  {
    name: "Middle East / Iran Zone",
    lat: 32.0,
    lon: 53.0,
    color: 0xef4444,
    desc: "Regional naval & airspace alert corridor",
  },
  {
    name: "Eastern Europe / Ukraine",
    lat: 49.0,
    lon: 31.5,
    color: 0xef4444,
    desc: "Active front line tactical surveillance zone",
  },
];

// Multi-colored Intelligence Beacons (Green, Orange, Cyan, White)
const INTELLIGENCE_BEACONS = [
  { lat: 51.5, lon: -0.1, color: 0x22c55e, label: "London Sensor Hub" },
  { lat: 48.8, lon: 2.3, color: 0x22c55e, label: "Paris Node" },
  { lat: 41.9, lon: 12.5, color: 0x22c55e, label: "Rome Monitor" },
  { lat: 25.2, lon: 55.3, color: 0xf97316, label: "Dubai Tactical Gateway" },
  { lat: 35.7, lon: 51.4, color: 0xef4444, label: "Tehran Sensor" },
  { lat: 19.0, lon: 72.8, color: 0xf97316, label: "Mumbai Intel Hub" },
  { lat: 28.6, lon: 77.2, color: 0x22c55e, label: "New Delhi Radar" },
  { lat: 35.7, lon: 139.7, color: 0x00f0ff, label: "Tokyo Quantum Link" },
  { lat: 31.2, lon: 121.5, color: 0x22c55e, label: "Shanghai Feed" },
  { lat: 1.35, lon: 103.8, color: 0xf97316, label: "Singapore Choke Point" },
  { lat: -33.8, lon: 151.2, color: 0xffffff, label: "Sydney Deep Space Link" },
  { lat: 40.7, lon: -74.0, color: 0x00f0ff, label: "New York Data Center" },
  { lat: 37.7, lon: -122.4, color: 0x00f0ff, label: "Silicon Valley Gateway" },
  { lat: -23.5, lon: -46.6, color: 0xffffff, label: "Sao Paulo Relay" },
  { lat: -34.6, lon: -58.4, color: 0x22c55e, label: "Buenos Aires Sensor" },
  { lat: 30.0, lon: 31.2, color: 0xf97316, label: "Cairo Telemetry Node" },
];

const CYBER_ATTACKS = [
  { src: [-122.4, 37.7], dst: [53.0, 32.0], color: 0xef4444 },
  { src: [31.5, 49.0], dst: [139.0, 35.0], color: 0xf97316 },
  { src: [2.3, 48.8], dst: [30.0, 15.5], color: 0xa855f7 },
];

// Dynamic news-based hotspots (will be populated from news data)
let dynamicNewsHotspots = [];

// Location database for extracting coordinates from news
const LOCATION_DATABASE = {
  // Middle East
  iran: { lat: 32.4, lon: 53.7 },
  tehran: { lat: 35.7, lon: 51.4 },
  iraq: { lat: 33.2, lon: 43.7 },
  baghdad: { lat: 33.3, lon: 44.4 },
  syria: { lat: 34.8, lon: 38.9 },
  damascus: { lat: 33.5, lon: 36.3 },
  israel: { lat: 31.0, lon: 34.8 },
  "tel aviv": { lat: 32.1, lon: 34.8 },
  jerusalem: { lat: 31.8, lon: 35.2 },
  gaza: { lat: 31.5, lon: 34.5 },
  lebanon: { lat: 33.8, lon: 35.8 },
  beirut: { lat: 33.9, lon: 35.5 },
  jordan: { lat: 30.6, lon: 36.2 },
  amman: { lat: 31.9, lon: 35.9 },
  "saudi arabia": { lat: 23.9, lon: 45.1 },
  riyadh: { lat: 24.7, lon: 46.7 },
  dubai: { lat: 25.2, lon: 55.3 },
  uae: { lat: 23.4, lon: 53.8 },
  yemen: { lat: 15.5, lon: 48.5 },
  sanaa: { lat: 15.4, lon: 44.2 },
  oman: { lat: 21.5, lon: 55.9 },
  bahrain: { lat: 26.1, lon: 50.5 },
  qatar: { lat: 25.3, lon: 51.2 },
  kuwait: { lat: 29.3, lon: 47.5 },

  // Africa
  sudan: { lat: 12.9, lon: 30.2 },
  khartoum: { lat: 15.6, lon: 32.5 },
  egypt: { lat: 26.8, lon: 30.8 },
  cairo: { lat: 30.0, lon: 31.2 },
  ethiopia: { lat: 9.1, lon: 40.5 },
  "addis ababa": { lat: 9.0, lon: 38.7 },
  somalia: { lat: 5.2, lon: 46.2 },
  mogadishu: { lat: 2.0, lon: 45.3 },
  libya: { lat: 26.3, lon: 17.2 },
  tripoli: { lat: 32.9, lon: 13.2 },
  tunisia: { lat: 33.9, lon: 9.5 },
  algiers: { lat: 36.8, lon: 3.0 },
  morocco: { lat: 31.8, lon: -7.1 },
  rabat: { lat: 34.0, lon: -6.8 },
  nigeria: { lat: 9.1, lon: 8.7 },
  lagos: { lat: 6.5, lon: 3.4 },
  ghana: { lat: 7.9, lon: -1.0 },
  accra: { lat: 5.6, lon: -0.2 },
  kenya: { lat: -0.0, lon: 37.9 },
  nairobi: { lat: -1.3, lon: 36.8 },
  congo: { lat: -4.0, lon: 21.7 },
  kinshasa: { lat: -4.3, lon: 15.3 },
  "south africa": { lat: -30.6, lon: 22.9 },
  "cape town": { lat: -33.9, lon: 18.4 },

  // Europe
  ukraine: { lat: 48.4, lon: 31.2 },
  kyiv: { lat: 50.4, lon: 30.5 },
  russia: { lat: 61.5, lon: 105.3 },
  moscow: { lat: 55.8, lon: 37.6 },
  uk: { lat: 55.4, lon: -3.4 },
  london: { lat: 51.5, lon: -0.1 },
  france: { lat: 46.2, lon: 2.2 },
  paris: { lat: 48.9, lon: 2.4 },
  germany: { lat: 51.2, lon: 10.4 },
  berlin: { lat: 52.5, lon: 13.4 },
  italy: { lat: 41.9, lon: 12.6 },
  rome: { lat: 41.9, lon: 12.5 },
  spain: { lat: 40.5, lon: -3.7 },
  madrid: { lat: 40.4, lon: -3.7 },
  poland: { lat: 51.9, lon: 19.1 },
  warsaw: { lat: 52.2, lon: 21.0 },
  turkey: { lat: 38.9, lon: 35.2 },
  istanbul: { lat: 41.0, lon: 29.0 },

  // Asia
  china: { lat: 35.9, lon: 104.2 },
  beijing: { lat: 39.9, lon: 116.4 },
  japan: { lat: 36.2, lon: 138.3 },
  tokyo: { lat: 35.7, lon: 139.7 },
  india: { lat: 20.6, lon: 78.9 },
  delhi: { lat: 28.7, lon: 77.1 },
  mumbai: { lat: 19.1, lon: 72.9 },
  pakistan: { lat: 30.4, lon: 69.3 },
  islamabad: { lat: 33.7, lon: 73.1 },
  karachi: { lat: 24.9, lon: 67.0 },
  afghanistan: { lat: 33.9, lon: 67.7 },
  kabul: { lat: 34.5, lon: 69.2 },
  iraq: { lat: 33.2, lon: 43.7 },
  baghdad: { lat: 33.3, lon: 44.4 },
  iran: { lat: 32.4, lon: 53.7 },
  tehran: { lat: 35.7, lon: 51.4 },
  syria: { lat: 34.8, lon: 38.9 },
  damascus: { lat: 33.5, lon: 36.3 },
  israel: { lat: 31.0, lon: 34.8 },
  "tel aviv": { lat: 32.1, lon: 34.8 },
  palestine: { lat: 31.9, lon: 35.2 },
  gaza: { lat: 31.5, lon: 34.5 },
  "north korea": { lat: 40.3, lon: 127.5 },
  pyongyang: { lat: 39.0, lon: 125.7 },
  "south korea": { lat: 35.9, lon: 127.8 },
  seoul: { lat: 37.6, lon: 127.0 },
  taiwan: { lat: 23.7, lon: 120.9 },
  "hong kong": { lat: 22.4, lon: 114.1 },

  // Americas
  usa: { lat: 37.1, lon: -95.7 },
  washington: { lat: 38.9, lon: -77.0 },
  "new york": { lat: 40.7, lon: -74.0 },
  "los angeles": { lat: 34.1, lon: -118.2 },
  canada: { lat: 56.1, lon: -106.3 },
  ottawa: { lat: 45.4, lon: -75.7 },
  mexico: { lat: 23.6, lon: -102.6 },
  brazil: { lat: -14.2, lon: -51.9 },
  brasil: { lat: -14.2, lon: -51.9 },
  rio: { lat: -22.9, lon: -43.2 },
  "sao paulo": { lat: -23.5, lon: -46.6 },
  argentina: { lat: -38.4, lon: -63.6 },
  "buenos aires": { lat: -34.6, lon: -58.4 },
  colombia: { lat: 4.6, lon: -74.3 },
  venezuela: { lat: 6.4, lon: -66.6 },
  cuba: { lat: 21.5, lon: -77.8 },

  // Oceania
  australia: { lat: -25.3, lon: 133.8 },
  sydney: { lat: -33.9, lon: 151.2 },
  "new zealand": { lat: -40.9, lon: 174.9 },
  wellington: { lat: -41.3, lon: 174.8 },

  // Regions
  "middle east": { lat: 29.3, lon: 47.5 },
  "eastern europe": { lat: 48.4, lon: 31.2 },
  "western europe": { lat: 46.2, lon: 2.2 },
  "south asia": { lat: 20.6, lon: 78.9 },
  "east asia": { lat: 35.9, lon: 104.2 },
  "southeast asia": { lat: 12.9, lon: 105.0 },
  "north america": { lat: 37.1, lon: -95.7 },
  "south america": { lat: -14.2, lon: -51.9 },
  "sub-saharan africa": { lat: -0.0, lon: 25.0 },
  "north africa": { lat: 26.8, lon: 30.8 },
};

// News-to-marker color mapping based on content type
const NEWS_MARKER_COLORS = {
  conflict: 0xef4444, // Red - War, attack, military
  disaster: 0xf97316, // Orange - Earthquake, flood, hurricane
  politics: 0xf59e0b, // Yellow - Election, government
  technology: 0x00f0ff, // Cyan - Tech, AI, cyber
  economy: 0x22c55e, // Green - Economy, business
  health: 0xa855f7, // Purple - Health, pandemic
  environment: 0x10b981, // Emerald - Climate, environment
  general: 0x3b82f6, // Blue - General news
};

// =========================================================
// PROCEDURAL HIGH-RES NIGHT EARTH TEXTURE WITH CITY LIGHTS
// =========================================================
function createProceduralNightEarthTexture() {
  const c = document.createElement("canvas");
  c.width = 2048;
  c.height = 1024;
  const ctx = c.getContext("2d");

  // 1. Deep Midnight Blue Ocean Background
  const oceanGrad = ctx.createRadialGradient(1024, 512, 100, 1024, 512, 1000);
  oceanGrad.addColorStop(0, "#061326");
  oceanGrad.addColorStop(0.6, "#030a18");
  oceanGrad.addColorStop(1, "#01040e");
  ctx.fillStyle = oceanGrad;
  ctx.fillRect(0, 0, 2048, 1024);

  // Subtle graticule lines
  ctx.strokeStyle = "rgba(56, 189, 248, 0.04)";
  ctx.lineWidth = 1;
  for (let x = 0; x < 2048; x += 128) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 1024);
    ctx.stroke();
  }
  for (let y = 0; y < 1024; y += 128) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(2048, y);
    ctx.stroke();
  }

  // 2. Continents & Landmasses
  ctx.fillStyle = "#0a172a";
  ctx.strokeStyle = "#1e385c";
  ctx.lineWidth = 2;

  function toPx(lon, lat) {
    return [((lon + 180) / 360) * 2048, ((90 - lat) / 180) * 1024];
  }

  function drawLandmass(points) {
    ctx.beginPath();
    points.forEach(([lon, lat], i) => {
      const [px, py] = toPx(lon, lat);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  // Africa
  drawLandmass([
    [-17, 15],
    [-5, 36],
    [10, 37],
    [25, 32],
    [32, 31],
    [43, 12],
    [51, 12],
    [41, -11],
    [35, -24],
    [28, -34],
    [18, -34],
    [12, -18],
    [9, 4],
    [3, 6],
    [-17, 15],
  ]);

  // Europe & Asia
  drawLandmass([
    [-9, 36],
    [-9, 44],
    [0, 49],
    [5, 58],
    [28, 71],
    [60, 70],
    [100, 77],
    [140, 72],
    [170, 66],
    [140, 36],
    [122, 30],
    [108, 12],
    [98, 10],
    [80, 13],
    [68, 24],
    [54, 26],
    [44, 30],
    [36, 36],
    [28, 41],
    [14, 45],
    [3, 43],
    [-9, 36],
  ]);

  // Indian Subcontinent
  drawLandmass([
    [68, 24],
    [80, 13],
    [80, 8],
    [88, 22],
    [92, 22],
    [90, 26],
    [68, 24],
  ]);

  // North America
  drawLandmass([
    [-168, 66],
    [-160, 58],
    [-125, 49],
    [-117, 30],
    [-80, 25],
    [-77, 8],
    [-60, 10],
    [-64, 45],
    [-55, 52],
    [-65, 60],
    [-84, 70],
    [-130, 71],
    [-168, 66],
  ]);

  // South America
  drawLandmass([
    [-80, 8],
    [-35, -5],
    [-40, -22],
    [-55, -54],
    [-70, -54],
    [-75, -45],
    [-80, -5],
    [-80, 8],
  ]);

  // Australia
  drawLandmass([
    [114, -22],
    [115, -34],
    [135, -35],
    [150, -38],
    [153, -28],
    [143, -12],
    [130, -13],
    [114, -22],
  ]);

  // 3. Clustered Golden City Night Lights (NASA Black Marble Style)
  function drawCityLightCluster(lon, lat, intensity = 1.0, radius = 12) {
    const [cx, cy] = toPx(lon, lat);
    const grad = ctx.createRadialGradient(
      cx,
      cy,
      0,
      cx,
      cy,
      radius * intensity,
    );
    grad.addColorStop(0, "rgba(254, 240, 138, 0.95)");
    grad.addColorStop(0.35, "rgba(245, 158, 11, 0.65)");
    grad.addColorStop(0.7, "rgba(217, 119, 6, 0.25)");
    grad.addColorStop(1, "rgba(217, 119, 6, 0)");

    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, radius * intensity, 0, Math.PI * 2);
    ctx.fill();

    // Dense sparkling core dots
    for (let i = 0; i < 8; i++) {
      const ox = (Math.random() - 0.5) * radius * 0.8;
      const oy = (Math.random() - 0.5) * radius * 0.8;
      ctx.fillStyle = Math.random() > 0.4 ? "#fef08a" : "#fbbf24";
      ctx.fillRect(cx + ox, cy + oy, 1.5, 1.5);
    }
  }

  // Major Global Night Cities
  const majorCities = [
    // Europe
    [-0.1, 51.5],
    [2.3, 48.8],
    [13.4, 52.5],
    [12.5, 41.9],
    [-3.7, 40.4],
    [4.9, 52.4],
    [16.4, 48.2],
    [19.0, 47.5],
    [21.0, 52.2],
    [37.6, 55.7],
    // Middle East & Mediterranean
    [31.2, 30.0],
    [29.9, 31.2],
    [34.8, 32.1],
    [35.9, 31.9],
    [44.4, 33.3],
    [51.4, 35.7],
    [46.7, 24.7],
    [55.3, 25.2],
    [54.4, 24.5],
    [51.5, 25.3],
    // Asia
    [72.8, 19.0],
    [77.2, 28.6],
    [77.6, 12.9],
    [88.4, 22.6],
    [100.5, 13.8],
    [106.8, -6.2],
    [121.5, 31.2],
    [116.4, 39.9],
    [113.3, 23.1],
    [114.2, 22.3],
    [127.0, 37.5],
    [139.7, 35.7],
    [135.5, 34.7],
    // Americas
    [-74.0, 40.7],
    [-71.1, 42.4],
    [-75.2, 39.9],
    [-77.0, 38.9],
    [-87.6, 41.8],
    [-84.4, 33.7],
    [-80.2, 25.8],
    [-95.4, 29.8],
    [-118.2, 34.0],
    [-122.4, 37.8],
    [-46.6, -23.5],
    [-43.2, -22.9],
    [-58.4, -34.6],
    [-70.7, -33.4],
  ];

  majorCities.forEach(([lon, lat]) => {
    drawCityLightCluster(lon, lat, 1.2, 16);
  });

  // Connective Highway / Coastline light scatter
  for (let i = 0; i < 350; i++) {
    // Clustered across Europe/Mediterranean/Middle East
    const lon = (Math.random() - 0.1) * 75 + 5;
    const lat = (Math.random() - 0.1) * 45 + 15;
    const [px, py] = toPx(lon, lat);
    ctx.fillStyle =
      Math.random() > 0.5
        ? "rgba(254, 240, 138, 0.7)"
        : "rgba(245, 158, 11, 0.5)";
    ctx.fillRect(px, py, 1.2, 1.2);
  }

  // 4. Exact Red Hotspot Crisis Polygons (Matching Mockup)
  function drawRedCrisisZone(points) {
    ctx.beginPath();
    points.forEach(([lon, lat], i) => {
      const [px, py] = toPx(lon, lat);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    // Translucent glowing red fill
    ctx.fillStyle = "rgba(220, 38, 38, 0.42)";
    ctx.fill();
    // Bright red border outline
    ctx.strokeStyle = "rgba(248, 113, 113, 0.95)";
    ctx.lineWidth = 2.5;
    ctx.stroke();
  }

  // Zone 1: Sudan Conflict Zone
  drawRedCrisisZone([
    [22, 22],
    [36, 22],
    [38, 18],
    [37, 14],
    [35, 9],
    [25, 9],
    [22, 14],
    [22, 22],
  ]);

  // Zone 2: Middle East / Iran & Persian Gulf
  drawRedCrisisZone([
    [45, 39],
    [50, 38],
    [55, 38],
    [61, 37],
    [63, 31],
    [61, 25],
    [57, 26],
    [50, 30],
    [47, 30],
    [45, 34],
    [45, 39],
  ]);

  // Zone 3: Eastern Europe / Ukraine
  drawRedCrisisZone([
    [22, 48],
    [24, 52],
    [32, 52],
    [38, 50],
    [40, 48],
    [37, 46],
    [35, 47],
    [30, 46],
    [28, 45],
    [22, 48],
  ]);

  return new THREE.CanvasTexture(c);
}

function latLonToVector3(lat, lon, radius, alt = 0) {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lon + 180) * (Math.PI / 180);
  const r = radius + alt;
  return new THREE.Vector3(
    -r * Math.sin(phi) * Math.cos(theta),
    r * Math.cos(phi),
    r * Math.sin(phi) * Math.sin(theta),
  );
}

// =========================================================
// EXTRACT LOCATION FROM NEWS TEXT
// =========================================================
function extractLocationFromNews(title, description = "") {
  const text = (title + " " + description).toLowerCase();

  // Try to find location in text
  for (const [location, coords] of Object.entries(LOCATION_DATABASE)) {
    if (text.includes(location.toLowerCase())) {
      return coords;
    }
  }

  return null;
}

// =========================================================
// DETERMINE NEWS TYPE FROM CONTENT
// =========================================================
function determineNewsType(title, description = "") {
  const text = (title + " " + description).toLowerCase();

  const conflictKeywords = [
    "war",
    "attack",
    "military",
    "strike",
    "bomb",
    "missile",
    "conflict",
    "invasion",
    "troops",
    "battle",
    "terrorism",
    "terrorist",
  ];
  const disasterKeywords = [
    "earthquake",
    "flood",
    "hurricane",
    "typhoon",
    "tornado",
    "tsunami",
    "disaster",
    "emergency",
    "rescue",
  ];
  const politicsKeywords = [
    "election",
    "vote",
    "government",
    "president",
    "minister",
    "parliament",
    "politics",
    "democracy",
    "coup",
  ];
  const techKeywords = [
    "ai",
    "artificial intelligence",
    "cyber",
    "hack",
    "technology",
    "startup",
    "digital",
    "robot",
    "quantum",
  ];
  const economyKeywords = [
    "economy",
    "market",
    "stock",
    "trade",
    "business",
    "finance",
    "gdp",
    "inflation",
    "recession",
  ];
  const healthKeywords = [
    "health",
    "virus",
    "pandemic",
    "disease",
    "vaccine",
    "hospital",
    "medical",
    "covid",
  ];
  const envKeywords = [
    "climate",
    "environment",
    "pollution",
    "carbon",
    "emission",
    "renewable",
    "forest",
    "wildfire",
  ];

  for (const keyword of conflictKeywords) {
    if (text.includes(keyword)) return "conflict";
  }
  for (const keyword of disasterKeywords) {
    if (text.includes(keyword)) return "disaster";
  }
  for (const keyword of politicsKeywords) {
    if (text.includes(keyword)) return "politics";
  }
  for (const keyword of techKeywords) {
    if (text.includes(keyword)) return "technology";
  }
  for (const keyword of economyKeywords) {
    if (text.includes(keyword)) return "economy";
  }
  for (const keyword of healthKeywords) {
    if (text.includes(keyword)) return "health";
  }
  for (const keyword of envKeywords) {
    if (text.includes(keyword)) return "environment";
  }

  return "general";
}

// =========================================================
// CREATE DYNAMIC NEWS HOTSPOTS ON GLOBE
// =========================================================
function createNewsHotspot(article, location, type, index) {
  const radius = 54;
  const pos = latLonToVector3(
    location.lat,
    location.lon,
    radius,
    0.5 + (index % 3) * 0.3,
  );

  const color = NEWS_MARKER_COLORS[type] || NEWS_MARKER_COLORS.general;

  // Create marker group
  const markerGroup = new THREE.Group();

  // Center core dot
  const dotGeom = new THREE.SphereGeometry(0.8, 8, 8);
  const dotMat = new THREE.MeshBasicMaterial({ color: color });
  const dot = new THREE.Mesh(dotGeom, dotMat);
  markerGroup.add(dot);

  // Pulsing ring
  const ringGeom = new THREE.RingGeometry(1.2, 1.8, 16);
  const ringMat = new THREE.MeshBasicMaterial({
    color: color,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.8,
  });
  const ring = new THREE.Mesh(ringGeom, ringMat);
  ring.lookAt(0, 0, 0);
  markerGroup.add(ring);

  // Outer glow ring
  const glowGeom = new THREE.RingGeometry(2.2, 2.8, 16);
  const glowMat = new THREE.MeshBasicMaterial({
    color: color,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.4,
  });
  const glow = new THREE.Mesh(glowGeom, glowMat);
  glow.lookAt(0, 0, 0);
  markerGroup.add(glow);

  // Store article data for tooltip
  markerGroup.userData = {
    article: article,
    type: type,
    location: location,
    isNewsMarker: true,
  };

  markerGroup.position.copy(pos);

  return markerGroup;
}

// =========================================================
// UPDATE GLOBE WITH NEWS DATA
// =========================================================
async function updateGlobeWithNews() {
  try {
    const response = await fetch("/api/news/world-news");
    const data = await response.json();

    if (data.success && data.regions) {
      // Clear existing news hotspots
      if (newsHotspotsGroup) {
        while (newsHotspotsGroup.children.length > 0) {
          newsHotspotsGroup.remove(newsHotspotsGroup.children[0]);
        }
      }

      dynamicNewsHotspots = [];
      let markerIndex = 0;

      // Process each region's news
      Object.entries(data.regions).forEach(([regionKey, regionData]) => {
        regionData.articles.forEach((article) => {
          const location = extractLocationFromNews(
            article.title,
            article.description,
          );

          if (location && markerIndex < 20) {
            // Limit to 20 markers
            const type = determineNewsType(article.title, article.description);
            const marker = createNewsHotspot(
              article,
              location,
              type,
              markerIndex,
            );

            newsHotspotsGroup.add(marker);
            dynamicNewsHotspots.push({
              marker: marker,
              article: article,
              type: type,
              location: location,
            });

            markerIndex++;
          }
        });
      });

      console.log(`Created ${markerIndex} dynamic news markers on globe`);
    }
  } catch (error) {
    console.error("Failed to update globe with news:", error);
  }
}

// =========================================================
// INITIALIZE 3D WORLD MONITOR
// =========================================================
export function initGlobe() {
  const globeCanvas = document.getElementById("globe-canvas");
  if (!globeCanvas || typeof THREE === "undefined") return;

  const w = globeCanvas.parentElement
    ? globeCanvas.parentElement.clientWidth || 340
    : 340;
  const h = globeCanvas.parentElement
    ? globeCanvas.parentElement.clientHeight || 300
    : 300;

  globeScene = new THREE.Scene();
  globeCamera = new THREE.PerspectiveCamera(45, w / h, 0.1, 1000);
  globeCamera.position.set(0, 20, 165);

  globeRenderer = new THREE.WebGLRenderer({
    canvas: globeCanvas,
    alpha: true,
    antialias: true,
  });
  globeRenderer.setSize(w, h);
  globeRenderer.setPixelRatio(window.devicePixelRatio);

  const radius = 54;

  // 1. Photorealistic Night Earth Sphere
  const earthTexture = createProceduralNightEarthTexture();
  const earthGeom = new THREE.SphereGeometry(radius, 64, 64);
  const earthMat = new THREE.MeshBasicMaterial({
    map: earthTexture,
  });
  earthMesh = new THREE.Mesh(earthGeom, earthMat);
  // Default orientation focusing on Africa / Europe / Middle East matching user's photo!
  earthMesh.rotation.y = -Math.PI * 0.42;
  earthMesh.rotation.x = 0.15;
  globeScene.add(earthMesh);

  // 2. Soft Atmospheric Halo Glow
  const atmosGeom = new THREE.SphereGeometry(radius + 3.5, 48, 48);
  const atmosMat = new THREE.MeshBasicMaterial({
    color: 0x00f0ff,
    transparent: true,
    opacity: 0.08,
    side: THREE.BackSide,
  });
  atmosphereMesh = new THREE.Mesh(atmosGeom, atmosMat);
  globeScene.add(atmosphereMesh);

  // 3. Hotspot Concentric Pulsing Radar Rings (Static crisis zones)
  hotspotsGroup = new THREE.Group();
  CRISIS_HOTSPOTS.forEach((spot) => {
    const pos = latLonToVector3(spot.lat, spot.lon, radius, 0.5);

    // Center Core Dot
    const dotGeom = new THREE.SphereGeometry(1.6, 12, 12);
    const dotMat = new THREE.MeshBasicMaterial({ color: 0xff2233 });
    const dot = new THREE.Mesh(dotGeom, dotMat);
    dot.position.copy(pos);
    hotspotsGroup.add(dot);

    // Expanding Radar Ring 1
    const ringGeom = new THREE.RingGeometry(2.4, 3.4, 24);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xef4444,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.85,
    });
    const ring = new THREE.Mesh(ringGeom, ringMat);
    ring.position.copy(pos);
    ring.lookAt(0, 0, 0);
    hotspotsGroup.add(ring);

    // Expanding Radar Ring 2
    const ring2Geom = new THREE.RingGeometry(5.0, 6.0, 24);
    const ring2Mat = new THREE.MeshBasicMaterial({
      color: 0xf87171,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.5,
    });
    const ring2 = new THREE.Mesh(ring2Geom, ring2Mat);
    ring2.position.copy(pos);
    ring2.lookAt(0, 0, 0);
    hotspotsGroup.add(ring2);
  });
  earthMesh.add(hotspotsGroup);

  // 4. Multi-colored Intelligence Beacons
  beaconsGroup = new THREE.Group();
  INTELLIGENCE_BEACONS.forEach((b) => {
    const pos = latLonToVector3(b.lat, b.lon, radius, 0.8);

    // Glowing beacon sphere
    const bGeom = new THREE.SphereGeometry(1.2, 10, 10);
    const bMat = new THREE.MeshBasicMaterial({ color: b.color });
    const beacon = new THREE.Mesh(bGeom, bMat);
    beacon.position.copy(pos);
    beaconsGroup.add(beacon);

    // Outer faint pulse ring
    const hGeom = new THREE.RingGeometry(1.8, 2.5, 16);
    const hMat = new THREE.MeshBasicMaterial({
      color: b.color,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.6,
    });
    const halo = new THREE.Mesh(hGeom, hMat);
    halo.position.copy(pos);
    halo.lookAt(0, 0, 0);
    beaconsGroup.add(halo);
  });
  earthMesh.add(beaconsGroup);

  // 5. Cyber Threat Arcs
  cyberArcsGroup = new THREE.Group();
  CYBER_ATTACKS.forEach((att) => {
    const v1 = latLonToVector3(att.src[1], att.src[0], radius, 0.5);
    const v2 = latLonToVector3(att.dst[1], att.dst[0], radius, 0.5);
    const mid = new THREE.Vector3().addVectors(v1, v2).multiplyScalar(0.5);
    mid.normalize().multiplyScalar(radius + 18);

    const curve = new THREE.QuadraticBezierCurve3(v1, mid, v2);
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(curve.getPoints(35)),
      new THREE.LineBasicMaterial({
        color: att.color,
        transparent: true,
        opacity: 0.75,
      }),
    );
    cyberArcsGroup.add(line);
  });
  earthMesh.add(cyberArcsGroup);

  // 6. ISS Satellite Orbit
  issGroup = new THREE.Group();
  const issOrbit = new THREE.Mesh(
    new THREE.RingGeometry(radius + 13, radius + 13.8, 64),
    new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.4,
    }),
  );
  issOrbit.rotation.x = Math.PI / 3;
  issGroup.add(issOrbit);

  const issBody = new THREE.Mesh(
    new THREE.BoxGeometry(3.5, 1.5, 1.5),
    new THREE.MeshBasicMaterial({ color: 0xffffff }),
  );
  const issSolar1 = new THREE.Mesh(
    new THREE.BoxGeometry(1, 6, 0.4),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8 }),
  );
  issSolar1.position.x = -2.5;
  const issSolar2 = issSolar1.clone();
  issSolar2.position.x = 2.5;
  issBody.add(issSolar1);
  issBody.add(issSolar2);
  issBody.position.set(radius + 13.4, 0, 0);
  issOrbit.add(issBody);
  earthMesh.add(issGroup);

  // 7. Dynamic News Hotspots Group
  newsHotspotsGroup = new THREE.Group();
  earthMesh.add(newsHotspotsGroup);

  // Mouse Drag Orbit & Scroll Zoom
  globeCanvas.addEventListener("mousedown", (e) => {
    isGlobeDragging = true;
    prevMouseX = e.clientX;
    prevMouseY = e.clientY;
  });

  window.addEventListener("mousemove", (e) => {
    if (!isGlobeDragging || !earthMesh) return;
    earthMesh.rotation.y += (e.clientX - prevMouseX) * 0.008;
    earthMesh.rotation.x += (e.clientY - prevMouseY) * 0.008;
    prevMouseX = e.clientX;
    prevMouseY = e.clientY;
  });

  window.addEventListener("mouseup", () => {
    isGlobeDragging = false;
  });

  globeCanvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      globeCamera.position.z = Math.max(
        90,
        Math.min(250, globeCamera.position.z + e.deltaY * 0.1),
      );
    },
    { passive: false },
  );

  document.getElementById("globe-zoom-in")?.addEventListener("click", () => {
    globeCamera.position.z = Math.max(90, globeCamera.position.z - 20);
  });
  document.getElementById("globe-zoom-out")?.addEventListener("click", () => {
    globeCamera.position.z = Math.min(250, globeCamera.position.z + 20);
  });
  document.getElementById("globe-reset")?.addEventListener("click", () => {
    globeCamera.position.set(0, 20, 165);
    earthMesh.rotation.set(0.15, -Math.PI * 0.42, 0);
  });

  document.querySelectorAll(".mode-btn").forEach((btn) => {
    btn.addEventListener("click", function () {
      const text = this.textContent.trim().toUpperCase();
      setGlobeMode(text, this);
    });
  });

  document.getElementById("sat-reload-btn")?.addEventListener("click", () => {
    updateGlobeWithNews();
  });

  // Initial news fetch for globe
  updateGlobeWithNews();

  // Auto-refresh news on globe every 5 minutes
  setInterval(updateGlobeWithNews, 300000);

  animateGlobe();
}

export function setGlobeMode(mode, btnEl) {
  state.globeMode = mode;
  document
    .querySelectorAll(".satellite-card .mode-btn")
    .forEach((b) => b.classList.remove("active"));
  if (btnEl) btnEl.classList.add("active");

  const globeCanvas = document.getElementById("globe-canvas");
  const map2DCanvas = document.getElementById("map-2d-canvas");

  if (mode === "2D") {
    if (globeCanvas) globeCanvas.style.display = "none";
    if (map2DCanvas) {
      map2DCanvas.style.display = "block";
      render2DMap();
    }
  } else {
    if (map2DCanvas) map2DCanvas.style.display = "none";
    if (globeCanvas) globeCanvas.style.display = "block";

    if (cyberArcsGroup)
      cyberArcsGroup.visible = mode === "3D" || mode === "CYBER";
    if (issGroup) issGroup.visible = mode === "3D" || mode === "ISS";
    if (hotspotsGroup) hotspotsGroup.visible = true;
    if (newsHotspotsGroup)
      newsHotspotsGroup.visible = mode === "3D" || mode === "NEWS";
  }
}

export function render2DMap() {
  const c = document.getElementById("map-2d-canvas");
  if (!c) return;
  c.width = c.clientWidth || 320;
  c.height = c.clientHeight || 280;
  const ctx = c.getContext("2d");

  ctx.fillStyle = "#020817";
  ctx.fillRect(0, 0, c.width, c.height);

  ctx.strokeStyle = "rgba(56, 189, 248, 0.1)";
  ctx.lineWidth = 1;
  for (let x = 0; x < c.width; x += 32) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, c.height);
    ctx.stroke();
  }
  for (let y = 0; y < c.height; y += 32) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(c.width, y);
    ctx.stroke();
  }

  // Draw 2D Crisis Hotspots
  CRISIS_HOTSPOTS.forEach((s) => {
    const px = ((s.lon + 180) / 360) * c.width;
    const py = ((90 - s.lat) / 180) * c.height;

    // Red radar pulse
    ctx.fillStyle = "rgba(239, 68, 68, 0.35)";
    ctx.beginPath();
    ctx.arc(px, py, 14, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#ef4444";
    ctx.beginPath();
    ctx.arc(px, py, 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#f87171";
    ctx.font = "bold 9px monospace";
    ctx.fillText(s.name, px + 8, py + 3);
  });

  // Draw dynamic news hotspots on 2D map
  dynamicNewsHotspots.forEach((hotspot) => {
    const px = ((hotspot.location.lon + 180) / 360) * c.width;
    const py = ((90 - hotspot.location.lat) / 180) * c.height;

    const color =
      NEWS_MARKER_COLORS[hotspot.type] || NEWS_MARKER_COLORS.general;
    const colorHex = "#" + color.toString(16).padStart(6, "0");

    // Draw marker
    ctx.fillStyle = colorHex;
    ctx.beginPath();
    ctx.arc(px, py, 6, 0, Math.PI * 2);
    ctx.fill();

    // Draw glow
    ctx.fillStyle = colorHex + "40";
    ctx.beginPath();
    ctx.arc(px, py, 12, 0, Math.PI * 2);
    ctx.fill();

    // Draw title
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 8px monospace";
    ctx.fillText(hotspot.article.title.substring(0, 30), px + 10, py + 3);
  });
}

function animateGlobe() {
  requestAnimationFrame(animateGlobe);
  globeAnimTime += 0.02;

  if (earthMesh && !isGlobeDragging && state.globeMode !== "2D") {
    earthMesh.rotation.y += 0.0012;
    if (issGroup) issGroup.rotation.z += 0.004;

    // Pulse radar rings on hotspots
    if (hotspotsGroup) {
      const scale = 1 + Math.sin(globeAnimTime * 4) * 0.08;
      hotspotsGroup.scale.set(scale, scale, scale);
    }

    // Pulse news markers
    if (newsHotspotsGroup) {
      newsHotspotsGroup.children.forEach((marker, index) => {
        const pulseScale = 1 + Math.sin(globeAnimTime * 3 + index * 0.5) * 0.15;
        marker.scale.set(pulseScale, pulseScale, pulseScale);
      });
    }
  }

  if (globeRenderer && globeScene && globeCamera && state.globeMode !== "2D") {
    globeRenderer.render(globeScene, globeCamera);
  }
}

// ==========================================
// WORLD NEWS OVERLAY
// ==========================================

let worldNewsData = null;
let newsRefreshInterval = null;
let newsTimerInterval = null;
let newsCountdown = 300; // 5 minutes in seconds
let currentNewsRegion = "all";

async function fetchWorldNews() {
  const refreshBtn = document.getElementById("news-refresh");
  const newsFeed = document.getElementById("news-feed");

  if (refreshBtn) refreshBtn.classList.add("spinning");

  try {
    const response = await fetch("/api/news/world-news");
    const data = await response.json();

    if (data.success) {
      worldNewsData = data;
      renderNewsFeed(data);
      updateRegionSummary(data);
      newsCountdown = 300;

      // Also update globe with news
      updateGlobeWithNews();
    }
  } catch (err) {
    console.error("Failed to fetch world news:", err);
    if (newsFeed) {
      newsFeed.innerHTML = `
        <div class="news-loading">
          <i class="fas fa-exclamation-triangle" style="color: var(--neon-red)"></i>
          <span>News feed unavailable</span>
        </div>
      `;
    }
  } finally {
    if (refreshBtn) refreshBtn.classList.remove("spinning");
  }
}

function renderNewsFeed(data) {
  const newsFeed = document.getElementById("news-feed");
  if (!newsFeed || !data.regions) return;

  let allArticles = [];

  Object.entries(data.regions).forEach(([regionKey, regionData]) => {
    if (currentNewsRegion === "all" || currentNewsRegion === regionKey) {
      regionData.articles.forEach((article) => {
        allArticles.push({
          ...article,
          region: regionKey,
          regionName: regionData.name,
          regionColor: regionData.color,
        });
      });
    }
  });

  // Sort by published date (newest first)
  allArticles.sort((a, b) => {
    if (a.published && b.published) {
      return new Date(b.published) - new Date(a.published);
    }
    return 0;
  });

  if (allArticles.length === 0) {
    newsFeed.innerHTML = `
      <div class="news-loading">
        <i class="fas fa-satellite-dish"></i>
        <span>No news found for this region</span>
      </div>
    `;
    return;
  }

  newsFeed.innerHTML = allArticles
    .map((article) => {
      let rawUrl = String(article.url || "").trim();
      if (!/^https?:\/\//i.test(rawUrl)) rawUrl = "#";
      const safeUrl = encodeURI(rawUrl)
        .replace(/'/g, "%27")
        .replace(/"/g, "%22");
      return `
    <div class="news-card" onclick="window.open('${safeUrl}', '_blank', 'noopener,noreferrer')">
      <div class="news-card-header">
        <span class="news-card-region ${escapeHtml(article.regionColor || "")}">${escapeHtml(article.regionName || "")}</span>
        <span class="news-card-source">${escapeHtml(article.source || "")}</span>
        <span class="news-card-time">${formatNewsTime(article.published)}</span>
      </div>
      <div class="news-card-title">${escapeHtml(article.title || "")}</div>
      ${article.description ? `<div class="news-card-desc">${escapeHtml(article.description)}</div>` : ""}
    </div>
  `;
    })
    .join("");
}

function updateRegionSummary(data) {
  const summary = document.getElementById("news-region-summary");
  if (!summary || !data.regions) return;

  summary.innerHTML = Object.entries(data.regions)
    .map(([key, region]) => {
      const safeKey = String(key).replace(/[^a-zA-Z0-9_-]/g, "");
      return `
    <div class="news-region-pill ${escapeHtml(region.color || "")}" data-region="${safeKey}" onclick="filterNewsByRegion('${safeKey}')">
      <span class="news-region-count">${Number(region.count) || 0}</span>
      <span>${escapeHtml(region.name || key)}</span>
    </div>
  `;
    })
    .join("");
}

function filterNewsByRegion(region) {
  currentNewsRegion = region;

  // Update filter buttons
  document.querySelectorAll(".news-region-filter").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.region === region);
  });

  // Re-render feed
  if (worldNewsData) {
    renderNewsFeed(worldNewsData);
  }
}

function formatNewsTime(published) {
  if (!published) return "";
  try {
    const date = new Date(published);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);

    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    return date.toLocaleDateString();
  } catch {
    return "";
  }
}

function escapeHtml(text) {
  if (!text) return "";
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function startNewsAutoRefresh() {
  // Clear existing intervals
  stopNewsAutoRefresh();

  // Fetch immediately
  fetchWorldNews();

  // Auto refresh every 5 minutes
  newsRefreshInterval = setInterval(fetchWorldNews, 300000);

  // Timer countdown
  newsTimerInterval = setInterval(() => {
    newsCountdown--;
    if (newsCountdown < 0) newsCountdown = 300;

    const mins = Math.floor(newsCountdown / 60);
    const secs = newsCountdown % 60;
    const timerEl = document.getElementById("news-timer");
    if (timerEl) {
      timerEl.textContent = `Auto-refresh: ${mins}:${secs.toString().padStart(2, "0")}`;
    }
  }, 1000);
}

function stopNewsAutoRefresh() {
  if (newsRefreshInterval) {
    clearInterval(newsRefreshInterval);
    newsRefreshInterval = null;
  }
  if (newsTimerInterval) {
    clearInterval(newsTimerInterval);
    newsTimerInterval = null;
  }
}

function initNewsOverlay() {
  // Region filter buttons
  document.querySelectorAll(".news-region-filter").forEach((btn) => {
    btn.addEventListener("click", () => {
      filterNewsByRegion(btn.dataset.region);
    });
  });

  // Refresh button
  const refreshBtn = document.getElementById("news-refresh");
  if (refreshBtn) {
    refreshBtn.addEventListener("click", fetchWorldNews);
  }

  // Watch for fullscreen changes
  const observer = new MutationObserver((mutations) => {
    mutations.forEach((mutation) => {
      if (mutation.attributeName === "class") {
        const card = document.querySelector(".satellite-card");
        if (card && card.classList.contains("card-fullscreen")) {
          startNewsAutoRefresh();
        } else {
          stopNewsAutoRefresh();
        }
      }
    });
  });

  const satelliteCard = document.querySelector(".satellite-card");
  if (satelliteCard) {
    observer.observe(satelliteCard, { attributes: true });
  }
}

// Export for use in dashboard.js
export {
  initNewsOverlay,
  fetchWorldNews,
  filterNewsByRegion,
  updateGlobeWithNews,
};
