// =========================================================
// RETRO PIXEL-ART AGENT TOWN MODULE (agent_town.js)
// EXACT 2.5D CO-WORKING HEADQUARTERS SIMULATION
// =========================================================

import { playSciFiSound } from "./state.js";
import { sendCommand } from "./websocket.js";

let canvas, ctx;
let animationFrameId = null;
let activeAgentKey = "ALICE";
let simTime = 0;

// Enhanced Agent Entities with personality, mood, and behavior systems
const AGENTS = {
  ALICE: {
    key: "ALICE",
    name: "Alice",
    role: "Executive AI & Strategy",
    room: "executive",
    x: 195,
    y: 252,
    homeX: 195,
    homeY: 252,
    targetX: 195,
    targetY: 252,
    isWalking: false,
    walkSpeed: 0.95,
    walkCycle: 0,
    facing: 1,
    currentEmote: null,
    emoteTimer: 0,
    poiWaitTimer: 0,
    wanderCooldown: Date.now() + 8000,
    waypointQueue: [],
    hairColor: "#854d0e",
    shirtColor: "#1e3a8a",
    skinColor: "#fde0c8",
    // Enhanced properties
    personality: { focus: 0.8, sociability: 0.6, intensity: 0.7 },
    mood: "focused", // focused, energetic, thoughtful, tired
    expertise: [
      "strategic planning",
      "ai orchestration",
      "resource management",
      "cross-team coordination",
    ],
    backstory:
      "Graduated top of her class from MIT AI Lab. Previously led strategy at three Fortune 500 tech companies before joining Jarvis AI.",
    // Animation timers
    stateTimer: 0,
    currentState: "typing",
    states: [
      "typing",
      "reading",
      "thinking",
      "reviewing",
      "idle",
      "collaborating",
    ],
    speechPool: [
      "Reviewing company memory & strategy.",
      "Analyzing quarterly performance metrics.",
      "Coordinating with department heads.",
      "Planning next phase development roadmap.",
      "Evaluating risk assessment reports.",
      "Optimizing resource allocation strategies.",
      "Preparing executive briefing for board meeting.",
      "Mentoring junior agents on strategic thinking.",
    ],
    lastInteraction: 0,
  },
  BOB: {
    key: "BOB",
    name: "Bob",
    role: "Linux Dev & Server Hub",
    room: "bullpen",
    x: 110,
    y: 70,
    homeX: 110,
    homeY: 70,
    targetX: 110,
    targetY: 70,
    isWalking: false,
    walkSpeed: 1.0,
    walkCycle: 0,
    facing: 1,
    currentEmote: null,
    emoteTimer: 0,
    poiWaitTimer: 0,
    wanderCooldown: Date.now() + 12000,
    waypointQueue: [],
    hairColor: "#334155",
    shirtColor: "#ea580c",
    skinColor: "#fcd34d",
    // Enhanced properties
    personality: { focus: 0.9, sociability: 0.4, intensity: 0.6 },
    mood: "focused",
    expertise: [
      "linux kernel",
      "devops automation",
      "server optimization",
      "bash scripting",
      "network protocols",
    ],
    backstory:
      "Self-taught Linux guru who compiled his first kernel at 14. Known for debugging impossible issues in record time.",
    // Animation timers
    stateTimer: 0,
    currentState: "typing",
    states: [
      "typing",
      "debugging",
      "monitoring",
      "scripting",
      "idle",
      "collaborating",
    ],
    speechPool: [
      "Compiling system diagnostics...",
      "Updating server security patches.",
      "Optimizing database query performance.",
      "Setting up new development environment.",
      "Monitoring network traffic patterns.",
      "Troubleshooting deployment pipeline issues.",
      "Fine-tuning kernel parameters for performance.",
      "Automating server provisioning with Ansible.",
    ],
    lastInteraction: 0,
  },
  CAROL: {
    key: "CAROL",
    name: "Carol",
    role: "Mobile ADB & Hardware",
    room: "bullpen",
    x: 235,
    y: 70,
    homeX: 235,
    homeY: 70,
    targetX: 235,
    targetY: 70,
    isWalking: false,
    walkSpeed: 1.05,
    walkCycle: 0,
    facing: 1,
    currentEmote: "😴",
    emoteTimer: 0,
    poiWaitTimer: 0,
    wanderCooldown: Date.now() + 16000,
    waypointQueue: [],
    hairColor: "#b91c1c",
    shirtColor: "#dc2626",
    skinColor: "#fde0c8",
    // Enhanced properties
    personality: { focus: 0.7, sociability: 0.8, intensity: 0.5 },
    mood: "energetic",
    expertise: [
      "mobile development",
      "android",
      "hardware integration",
      "usb debugging",
      "iot prototyping",
    ],
    backstory:
      "Former hardware hacker turned mobile specialist. Built her first robot at age 12.",
    // Animation timers
    stateTimer: 0,
    currentState: "sleeping",
    states: [
      "sleeping",
      "testing",
      "debugging",
      "charging",
      "idle",
      "collaborating",
    ],
    speechPool: [
      "Standby on Android ADB USB bridge.",
      "Testing latest mobile build deployment.",
      "Debugging hardware sensor integration.",
      "Optimizing battery consumption profiles.",
      "Setting up cross-device synchronization.",
      "Reviewing crash log analytics reports.",
      "Calibrating new IoT sensor array.",
      "Documenting hardware compatibility matrix.",
    ],
    lastInteraction: 0,
    // Special property for sleeping agent
    isSleeping: true,
  },
  DAVE: {
    key: "DAVE",
    name: "Dave",
    role: "Cyber Threat & Intel",
    room: "lab",
    x: 520,
    y: 260,
    homeX: 520,
    homeY: 260,
    targetX: 520,
    targetY: 260,
    isWalking: false,
    walkSpeed: 0.9,
    walkCycle: 0,
    facing: -1,
    currentEmote: null,
    emoteTimer: 0,
    poiWaitTimer: 0,
    wanderCooldown: Date.now() + 10000,
    waypointQueue: [],
    hairColor: "#1e293b",
    shirtColor: "#7c3aed",
    skinColor: "#fcd34d",
    // Enhanced properties
    personality: { focus: 0.85, sociability: 0.3, intensity: 0.9 },
    mood: "vigilant",
    expertise: [
      "threat hunting",
      "malware analysis",
      "network forensics",
      "zero-day research",
      "dark web monitoring",
    ],
    backstory:
      "Ex-military intelligence officer turned cybersecurity specialist. Spent 5 years in cyber warfare unit before private sector.",
    // Animation timers
    stateTimer: 0,
    currentState: "monitoring",
    states: [
      "monitoring",
      "analyzing",
      "investigating",
      "reporting",
      "idle",
      "collaborating",
    ],
    speechPool: [
      "Scanning global intelligence feeds.",
      "Analyzing potential security threats.",
      "Investigating suspicious network anomalies.",
      "Updating threat signature database.",
      "Coordinating with security operations team.",
      "Generating incident response playbooks.",
      "Analyzing new malware sample in sandbox.",
      "Tracking threat actor movement across dark web forums.",
    ],
    lastInteraction: 0,
  },
};

// =========================================================
// LIVING OFFICE SIMULATION: POIS, WAYPOINTS & NAVIGATION
// =========================================================

const OFFICE_POIS = [
  {
    id: "water_cooler",
    name: "Water Cooler",
    x: 245,
    y: 195,
    emote: "💧",
    duration: 7000,
    speech: "Staying hydrated while crunching data.",
  },
  {
    id: "coffee_machine",
    name: "Espresso Bar",
    x: 350,
    y: 195,
    emote: "☕",
    duration: 7500,
    speech: "Fresh double espresso brewing for neural speed.",
  },
  {
    id: "lounge_sofa",
    name: "Plush Sofa",
    x: 75,
    y: 230,
    emote: "✨",
    duration: 8000,
    speech: "Taking a quick breather to reflect on architecture.",
  },
  {
    id: "bookshelf",
    name: "Tech Library",
    x: 470,
    y: 65,
    emote: "📖",
    duration: 7000,
    speech: "Reading up on autonomous agent orchestration.",
  },
  {
    id: "printer",
    name: "Secure Printer",
    x: 75,
    y: 295,
    emote: "📄",
    duration: 6000,
    speech: "Printing the cryptographic security audit report.",
  },
  {
    id: "central_station",
    name: "Command Nexus",
    x: 350,
    y: 260,
    emote: "💡",
    duration: 6500,
    speech: "Reviewing cluster telemetry at the central nexus.",
  },
];

// Waypoint pathfinding between office zones
function getPathTo(startX, startY, endX, endY) {
  const waypoints = [];
  const isUpperStart = startY < 125;
  const isUpperEnd = endY < 125;

  if (isUpperStart && !isUpperEnd) {
    // Coming down from Bullpen: exit via central corridor
    waypoints.push({ x: 340, y: 135 });
    if (endX < 260 && endY > 200) {
      waypoints.push({ x: 260, y: 200 });
    } else if (endX > 400 && endY > 200) {
      waypoints.push({ x: 380, y: 200 });
    }
  } else if (!isUpperStart && isUpperEnd) {
    // Going up to Bullpen: enter central corridor first
    if (startX < 260 && startY > 200) {
      waypoints.push({ x: 260, y: 200 });
    } else if (startX > 400 && startY > 200) {
      waypoints.push({ x: 380, y: 200 });
    }
    waypoints.push({ x: 340, y: 135 });
  } else if (startX < 280 && endX > 400 && startY > 150) {
    // Executive Suite to Tech Lab
    waypoints.push({ x: 340, y: 220 });
  } else if (startX > 400 && endX < 280 && startY > 150) {
    // Tech Lab to Executive Suite
    waypoints.push({ x: 340, y: 220 });
  }

  waypoints.push({ x: endX, y: endY });
  return waypoints;
}

const AGENT_DIALOGUES = {
  "ALICE-BOB": [
    [
      "Bob, server CPU and Redis cache status kaisa chal raha hai?",
      "Alice, bilkul smooth! Response time 4ms hai.",
    ],
    [
      "Any bottlenecks detected in background jobs, Bob?",
      "Negative, memory garbage collection is running clean.",
    ],
    [
      "Bob, next release architecture ready hai review ke liye?",
      "Pull request ready hai Alice, check kar sakti hain!",
    ],
  ],
  "BOB-CAROL": [
    [
      "Carol, mobile ADB bridge active hai?",
      "Haan Bob! USB bridge online hai aur 60 FPS par stream ho raha hai.",
    ],
    [
      "Carol, coffee break par chalna hai?",
      "Zaroor! Espresso corner par milte hain.",
    ],
    [
      "Carol, packet transmission metrics kaise hain?",
      "All green Bob, ping latency under 12ms!",
    ],
  ],
  "ALICE-DAVE": [
    [
      "Dave, security threat surface analyze hua?",
      "Yes Alice, zero anomalies in network logs today.",
    ],
    [
      "Dave, system hardening report chahiye executive briefing ke liye.",
      "Exporting encrypted PDF now, Alice.",
    ],
    [
      "Dave, any suspicious inbound ports?",
      "All firewalls locked down tight, Alice.",
    ],
  ],
  "CAROL-DAVE": [
    [
      "Dave, mobile sandbox isolation test complete?",
      "Passed with 100% score Carol, zero leaks.",
    ],
    [
      "Dave, coffee ready hai?",
      "Double shot espresso is what fuels the cyber engine!",
    ],
  ],
  "ALICE-CAROL": [
    [
      "Carol, hardware metrics stable hain?",
      "Stable hain Alice! Battery consumption normal hai.",
    ],
    [
      "Great work on the mobile bridge sync, Carol.",
      "Thanks Alice! Pushing latest test build now.",
    ],
  ],
  "BOB-DAVE": [
    [
      "Dave, system logs me koi suspicious daemon to nahi?",
      "Clear Bob, iptables rule filters are solid.",
    ],
    [
      "Compile complete Dave, sandbox ready for payload analysis.",
      "Launching binary inspection now, Bob.",
    ],
  ],
};

function updateAgentWalking(agent) {
  const now = Date.now();

  // 1. Task Sprint override (if executing, sprint straight home)
  if (agent.status === "executing") {
    const distToHome = Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY);
    if (distToHome > 5) {
      if (
        !agent.isWalking ||
        agent.targetX !== agent.homeX ||
        agent.targetY !== agent.homeY
      ) {
        agent.waypointQueue = getPathTo(
          agent.x,
          agent.y,
          agent.homeX,
          agent.homeY,
        );
        const nextWp = agent.waypointQueue.shift();
        if (nextWp) {
          agent.targetX = nextWp.x;
          agent.targetY = nextWp.y;
        }
        agent.isWalking = true;
        agent.walkSpeed = 2.8; // Fast sprint!
        agent.currentEmote = "⚡";
        agent.emoteTimer = now + 8000;
        agent.poiWaitTimer = 0;
      }
    } else {
      // Reached desk
      agent.x = agent.homeX;
      agent.y = agent.homeY;
      agent.isWalking = false;
      agent.currentState = "typing";
    }
  }

  // 2. Active movement along waypoints
  if (agent.isWalking) {
    const dx = agent.targetX - agent.x;
    const dy = agent.targetY - agent.y;
    const dist = Math.hypot(dx, dy);

    if (dx > 0.6) agent.facing = 1;
    else if (dx < -0.6) agent.facing = -1;

    const speed = agent.walkSpeed || 1.0;
    agent.walkCycle = (agent.walkCycle || 0) + 0.18 * speed;

    if (dist <= speed) {
      agent.x = agent.targetX;
      agent.y = agent.targetY;

      // Check if more waypoints in queue
      if (agent.waypointQueue && agent.waypointQueue.length > 0) {
        const nextWp = agent.waypointQueue.shift();
        agent.targetX = nextWp.x;
        agent.targetY = nextWp.y;
      } else {
        // Final destination reached!
        agent.isWalking = false;
        agent.walkCycle = 0;

        // Is it home desk?
        const isHome =
          Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY) < 5;
        if (isHome) {
          agent.x = agent.homeX;
          agent.y = agent.homeY;
          agent.wanderCooldown = now + 18000 + Math.random() * 25000;
          if (agent.name === "Carol" && agent.status !== "executing") {
            agent.currentState = "sleeping";
            agent.isSleeping = true;
          }
        } else {
          // Reached POI!
          agent.poiWaitTimer = now + (agent.currentPoiDuration || 7000);
          if (agent.currentPoiEmote) {
            agent.currentEmote = agent.currentPoiEmote;
            agent.emoteTimer = now + (agent.currentPoiDuration || 7000);
          }
          if (agent.currentPoiSpeech && Math.random() < 0.7) {
            triggerTownSpeech(
              agent.key || agent.name.toUpperCase(),
              agent.currentPoiSpeech,
            );
          }
        }
      }
    } else {
      agent.x += (dx / dist) * speed;
      agent.y += (dy / dist) * speed;
    }
    return;
  }

  // 3. Waiting at POI
  if (agent.poiWaitTimer && now > agent.poiWaitTimer) {
    agent.poiWaitTimer = 0;
    // Walk back home
    agent.waypointQueue = getPathTo(agent.x, agent.y, agent.homeX, agent.homeY);
    const nextWp = agent.waypointQueue.shift();
    if (nextWp) {
      agent.targetX = nextWp.x;
      agent.targetY = nextWp.y;
    }
    agent.isWalking = true;
    agent.walkSpeed = 0.95 + Math.random() * 0.25;
    agent.currentEmote = null;
    return;
  }

  // 4. Deciding to wander from home desk
  const isHome = Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY) < 5;
  if (isHome && !agent.poiWaitTimer && agent.status !== "executing") {
    if (now > (agent.wanderCooldown || 0)) {
      // Pick random POI
      const poi = OFFICE_POIS[Math.floor(Math.random() * OFFICE_POIS.length)];
      agent.waypointQueue = getPathTo(agent.x, agent.y, poi.x, poi.y);
      const nextWp = agent.waypointQueue.shift();
      if (nextWp) {
        agent.targetX = nextWp.x;
        agent.targetY = nextWp.y;
      }
      agent.isWalking = true;
      agent.walkSpeed = 0.85 + Math.random() * 0.3;
      agent.currentPoiDuration = poi.duration;
      agent.currentPoiEmote = poi.emote;
      agent.currentPoiSpeech = poi.speech;
      agent.currentEmote = poi.emote;
      agent.emoteTimer = now + 5000;
      if (agent.isSleeping) {
        agent.isSleeping = false;
        agent.currentState = "idle";
      }
      agent.wanderCooldown = now + 45000; // Reset
    }
  }
}

export function initAgentTown() {
  canvas = document.getElementById("town-pixel-canvas");
  if (!canvas) return;
  ctx = canvas.getContext("2d");

  // Logical resolution for crisp retro pixel art
  canvas.width = 700;
  canvas.height = 380;
  ctx.imageSmoothingEnabled = false;

  // --- Agent Interaction Enhancements ---
  setupTopPillsInteraction();
  setupKeyboardInteraction();
  initAgentHoverTooltip(); // New: Hover tooltip support
  renderLoop();
}

// =========================================================
// AGENT BEHAVIOR & INTERACTION SYSTEMS
// =========================================================

function updateAgentBehaviors() {
  for (const [key, agent] of Object.entries(AGENTS)) {
    // 1. Physical office movement and walking
    updateAgentWalking(agent);

    // Update state timers
    agent.stateTimer += 0.035;

    // State transition logic
    if (agent.stateTimer > getStateDuration(agent)) {
      transitionToNextState(agent);
      agent.stateTimer = 0;
    }

    // Mood fluctuations (slow changes)
    updateAgentMood(agent);

    // Update speech based on state and mood
    updateAgentSpeech(agent);
  }

  // Update ambient dialogue system
  updateAmbientDialogue();
}

function getStateDuration(agent) {
  // Base duration modified by personality and mood
  const baseDuration = 5.0; // seconds
  const focusFactor = 1.0 - agent.personality.focus * 0.5; // More focused = longer states
  const intensityFactor = 0.5 + agent.personality.intensity * 0.5; // More intense = more variation

  return baseDuration * focusFactor * (0.5 + Math.random() * intensityFactor);
}

function transitionToNextState(agent) {
  const currentIndex = agent.states.indexOf(agent.currentState);
  const nextIndex =
    (currentIndex + 1 + Math.floor(Math.random() * 2)) % agent.states.length;
  agent.currentState = agent.states[nextIndex];

  // Update legacy state property for compatibility
  agent.state = agent.currentState;

  // Trigger special behaviors for certain states
  handleSpecialState(agent);
}

function handleSpecialState(agent) {
  switch (agent.currentState) {
    case "typing":
      // Typing animation already handled in drawPixelHuman
      break;
    case "reading":
      agent.speech = getRandomSpeechFromPool(agent, "reading");
      break;
    case "thinking":
      // Add thinking pose/animation
      break;
    case "reviewing":
      agent.speech = getRandomSpeechFromPool(agent, "reviewing");
      break;
    case "idle":
      // Add idle behaviors like looking around, stretching
      break;
    case "debugging":
      agent.speech = getRandomSpeechFromPool(agent, "debugging");
      break;
    case "monitoring":
      agent.speech = getRandomSpeechFromPool(agent, "monitoring");
      break;
    case "analyzing":
      agent.speech = getRandomSpeechFromPool(agent, "analyzing");
      break;
    case "investigating":
      agent.speech = getRandomSpeechFromPool(agent, "investigating");
      break;
    case "reporting":
      agent.speech = getRandomSpeechFromPool(agent, "reporting");
      break;
    case "scripting":
      agent.speech = getRandomSpeechFromPool(agent, "scripting");
      break;
    case "testing":
      agent.speech = getRandomSpeechFromPool(agent, "testing");
      break;
    case "charging":
      agent.speech = getRandomSpeechFromPool(agent, "charging");
      break;
  }
}

function updateAgentMood(agent) {
  // Slow mood drift over time
  if (Math.random() < 0.001) {
    // 0.1% chance per frame to consider mood change
    const moods = [
      "focused",
      "energetic",
      "thoughtful",
      "tired",
      "vigilant",
      "playful",
    ];
    const currentIndex = moods.indexOf(agent.mood);
    let newIndex = currentIndex;

    // Tend to stay in same mood but allow gradual shifts
    if (Math.random() < 0.3) {
      const shift = Math.random() < 0.5 ? -1 : 1;
      newIndex = (currentIndex + shift + moods.length) % moods.length;
    }

    agent.mood = moods[newIndex];
  }
}

function triggerAgentInteraction(agent1, agent2) {
  // Enhanced interaction system with richer social dynamics
  const now = Date.now();
  agent1.lastInteraction = now;
  agent2.lastInteraction = now;

  // Face each other
  agent1.facing = agent1.x < agent2.x ? 1 : -1;
  agent2.facing = agent2.x < agent1.x ? 1 : -1;

  // Show conversation emote on both
  agent1.currentEmote = "💬";
  agent1.emoteTimer = now + 4500;
  agent2.currentEmote = "💬";
  agent2.emoteTimer = now + 4500;

  // Check tailored dialogues first
  const pairKey1 = `${agent1.key}-${agent2.key}`;
  const pairKey2 = `${agent2.key}-${agent1.key}`;
  const pairList = AGENT_DIALOGUES[pairKey1] || AGENT_DIALOGUES[pairKey2];

  if (pairList && pairList.length > 0 && Math.random() < 0.7) {
    const pair = pairList[Math.floor(Math.random() * pairList.length)];
    const line1 = AGENT_DIALOGUES[pairKey1] ? pair[0] : pair[1];
    const line2 = AGENT_DIALOGUES[pairKey1] ? pair[1] : pair[0];

    triggerTownSpeech(agent1.key, line1);
    setTimeout(() => {
      triggerTownSpeech(agent2.key, line2);
    }, 1800);
    return;
  }

  // Track conversation history
  const convKey1 = `${agent1.name}-${agent2.name}`;
  if (!DIALOGUE_STATE.agentConversations[convKey1]) {
    DIALOGUE_STATE.agentConversations[convKey1] = {
      count: 0,
      lastTime: now,
      topics: [],
    };
  }

  const conversation = DIALOGUE_STATE.agentConversations[convKey1];
  conversation.count++;
  conversation.lastTime = now;

  // Determine interaction type based on personalities and context
  const interactionType = getInteractionType(agent1, agent2);

  // Apply interaction effects
  applyInteractionEffects(agent1, agent2, interactionType);

  const interactionSpeech = getInteractionSpeech(
    agent1,
    agent2,
    interactionType,
  );
  if (interactionSpeech) {
    triggerTownSpeech(agent1.key, interactionSpeech);
    if (Math.random() < 0.6) {
      setTimeout(() => {
        const reply = getInteractionSpeech(agent2, agent1, interactionType);
        if (reply) triggerTownSpeech(agent2.key, reply);
      }, 1600);
    }
  }

  // Occasionally trigger a collaborative state based on sociability
  const collabChance =
    0.05 +
    (agent1.personality.sociability + agent2.personality.sociability) * 0.1;
  if (Math.random() < collabChance) {
    agent1.currentState = "collaborating";
    agent1.state = "collaborating";
    agent2.currentState = "collaborating";
    agent2.state = "collaborating";

    agent1.speech = getCollaborativeSpeech(agent1, agent2);
    agent2.speech = getCollaborativeSpeech(agent2, agent1);
  }
}

// Determine type of interaction based on agent personalities
function getInteractionType(agent1, agent2) {
  // High sociability agents are more likely to socialize
  const soc1 = agent1.personality.sociability;
  const soc2 = agent2.personality.sociability;

  if (soc1 > 0.7 && soc2 > 0.7) {
    return Math.random() < 0.6 ? "social" : "task";
  } else if (soc1 < 0.3 || soc2 < 0.3) {
    return Math.random() < 0.7 ? "task" : "brief";
  } else {
    const rand = Math.random();
    if (rand < 0.4) return "task";
    if (rand < 0.7) return "brief";
    return "social";
  }
}

// Apply effects of interaction on agents
function applyInteractionEffects(agent1, agent2, interactionType) {
  switch (interactionType) {
    case "social":
      // Social interaction boosts mood slightly
      if (agent1.mood === "tired" && Math.random() < 0.3)
        agent1.mood = "thoughtful";
      if (agent2.mood === "tired" && Math.random() < 0.3)
        agent2.mood = "thoughtful";
      break;

    case "task":
      // Task interaction increases focus temporarily
      agent1.mood = "focused";
      agent2.mood = "focused";
      break;

    case "brief":
      // Brief acknowledgement, minimal effect
      break;
  }
}

// Get speech appropriate for interaction type
function getInteractionSpeech(agent, otherAgent, interactionType) {
  const name = otherAgent.name;

  switch (interactionType) {
    case "social":
      const socialLines = [
        `Hey ${name}, how's your day going?`,
        `Just wanted to check in with you, ${name}.`,
        `Liked your approach on that last thing, ${name}.`,
        `Hey ${name}, want to grab virtual coffee later?`,
        `${name}'s been doing great work lately.`,
      ];
      return socialLines[Math.floor(Math.random() * socialLines.length)];

    case "task":
      const taskLines = [
        `${name}, can you take a look at this when you get a chance?`,
        `Coordinating with ${name} on the deployment timeline.`,
        `Need ${name}'s expertise on this issue.`,
        `Following up with ${name} about the integration.`,
        `Syncing with ${name} on the API changes.`,
      ];
      return taskLines[Math.floor(Math.random() * taskLines.length)];

    case "brief":
      const briefLines = [
        `Hey ${name}.`,
        `${name}.`,
        `Quick question for ${name}...`,
        `${name}, got a sec?`,
        `Checking in with ${name}.`,
      ];
      return briefLines[Math.floor(Math.random() * briefLines.length)];

    default:
      return null;
  }
}

// Get speech for collaborative state
function getCollaborativeSpeech(agent, otherAgent) {
  const collabLines = [
    `Working with ${otherAgent.name} on this.`,
    `Combining insights with ${otherAgent.name}.`,
    `${otherAgent.name} and I are tackling this together.`,
    `Collaborating with ${otherAgent.name} - great synergy!`,
    `Pairing up with ${otherAgent.name} on this task.`,
  ];
  return collabLines[Math.floor(Math.random() * collabLines.length)];
}

// Enhanced updateAgentInteractions with more sophisticated proximity detection
function updateAgentInteractions() {
  const agentKeys = Object.keys(AGENTS);
  const interactionDistance = 100; // Increased interaction radius

  for (let i = 0; i < agentKeys.length; i++) {
    for (let j = i + 1; j < agentKeys.length; j++) {
      const agent1 = AGENTS[agentKeys[i]];
      const agent2 = AGENTS[agentKeys[j]];

      // Calculate distance between agents
      const dx = agent1.x - agent2.x;
      const dy = agent1.y - agent2.y;
      const distance = Math.sqrt(dx * dx + dy * dy);

      // Interaction likelihood based on distance and time since last interaction
      const timeSinceLast =
        Date.now() - Math.max(agent1.lastInteraction, agent2.lastInteraction);
      const baseChance = 0.003; // Base 0.3% chance per frame
      const distanceFactor = Math.max(0, 1 - distance / interactionDistance);
      const timeFactor = Math.min(1, timeSinceLast / 30000); // Increases chance up to 30s

      const interactionChance = baseChance * distanceFactor * (1 + timeFactor);

      // If agents are within interaction range, check for interaction
      if (distance < interactionDistance && Math.random() < interactionChance) {
        triggerAgentInteraction(agent1, agent2);
      }

      // Visual acknowledgement - agents look at each other when nearby
      if (distance < 60) {
        // Store looking-at info for visual effect (handled in getAgentExpression)
        agent1.lookingAt = agent2.name;
        agent2.lookingAt = agent1.name;
      } else {
        delete agent1.lookingAt;
        delete agent2.lookingAt;
      }
    }
  }
}

// --- Hover Interaction: Dynamic Task Tooltip for Agents ---
let hoveredAgentKey = null;

export function initAgentHoverTooltip() {
  const canvasEl = document.getElementById("town-pixel-canvas");
  const tooltip = document.getElementById("agent-hover-tooltip");
  if (!canvasEl || !tooltip) return;

  // Map agent keys to their screen positions using the AGENTS object
  const updateTooltip = (agentKey, event) => {
    const agent = AGENTS[agentKey];
    if (!agent) {
      tooltip.style.display = "none";
      hoveredAgentKey = null;
      return;
    }
    const rect = canvasEl.getBoundingClientRect();
    const scaleX = canvasEl.width / rect.width;
    const scaleY = canvasEl.height / rect.height;
    const pixelX = event.clientX - rect.left;
    const pixelY = event.clientY - rect.top;

    // Check distance to the agent's sprite center
    const dist = Math.hypot(
      pixelX * scaleX - agent.x,
      pixelY * scaleY - agent.y,
    );

    if (dist < 25) {
      // Hover threshold
      hoveredAgentKey = agentKey;
      const raw = sub_agent_statuses[agentKey];
      const status =
        typeof raw === "string"
          ? raw
          : (raw && typeof raw.status === "string" && raw.status) ||
            agent.status ||
            "Idle";
      const task =
        (raw && raw.current_task) ||
        agent.current_task ||
        agent.speech ||
        "Idle";
      const statusClass = String(status).toLowerCase();
      tooltip.style.left = `${event.clientX + 12}px`;
      tooltip.style.top = `${event.clientY + 12}px`;
      tooltip.style.display = "block";
      tooltip.innerHTML = `
        <strong>${agent.name}</strong><br>
        <small>${agent.role}</small><br>
        <span class="status-${statusClass}">${status}</span><br>
        <small>${task}</small>
      `;
    } else {
      if (hoveredAgentKey === agentKey) {
        tooltip.style.display = "none";
        hoveredAgentKey = null;
      }
    }
  };

  canvasEl.addEventListener("mousemove", (event) => {
    const rect = canvasEl.getBoundingClientRect();
    let found = false;
    for (const key of Object.keys(AGENTS)) {
      const agent = AGENTS[key];
      const scaleX = canvasEl.width / rect.width;
      const scaleY = canvasEl.height / rect.height;
      const pixelX = event.clientX - rect.left;
      const pixelY = event.clientY - rect.top;
      const dist = Math.hypot(
        pixelX * scaleX - agent.x,
        pixelY * scaleY - agent.y,
      );
      if (dist < 25) {
        found = true;
        updateTooltip(key, event);
        break;
      }
    }
    if (!found) {
      tooltip.style.display = "none";
      hoveredAgentKey = null;
    }
  });

  canvasEl.addEventListener("click", (event) => {
    if (hoveredAgentKey) {
      openAgentMissionDrawer(hoveredAgentKey);
      return;
    }
    const rect = canvasEl.getBoundingClientRect();
    const scaleX = canvasEl.width / rect.width;
    const scaleY = canvasEl.height / rect.height;
    const pixelX = (event.clientX - rect.left) * scaleX;
    const pixelY = (event.clientY - rect.top) * scaleY;

    for (const key of Object.keys(AGENTS)) {
      const agent = AGENTS[key];
      if (Math.hypot(pixelX - agent.x, pixelY - agent.y) < 32) {
        openAgentMissionDrawer(key);
        break;
      }
    }
  });

  canvasEl.addEventListener("mouseleave", () => {
    tooltip.style.display = "none";
    hoveredAgentKey = null;
  });
}

// Store real-time agent statuses from the backend
let sub_agent_statuses = {};

export function triggerAgentTaskSprint(agentKey, taskText = "") {
  const key = agentKey ? agentKey.toUpperCase() : "ALICE";
  const agent = AGENTS[key];
  if (!agent) return;

  agent.status = "executing";
  if (taskText) agent.current_task = taskText;
  agent.lastInteraction = Date.now();
  agent.burstTimer = Date.now() + 8000;
  agent.currentEmote = "⚡";
  agent.emoteTimer = Date.now() + 8000;
  agent.poiWaitTimer = 0; // Interrupt any coffee break immediately

  if (agent.isSleeping) {
    agent.isSleeping = false;
    agent.currentState = "typing";
  }

  // If away from home desk, sprint back immediately!
  const distToHome = Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY);
  if (distToHome > 4) {
    agent.waypointQueue = getPathTo(agent.x, agent.y, agent.homeX, agent.homeY);
    const nextWp = agent.waypointQueue.shift();
    if (nextWp) {
      agent.targetX = nextWp.x;
      agent.targetY = nextWp.y;
    }
    agent.isWalking = true;
    agent.walkSpeed = 2.8; // Fast sprint speed!
  } else {
    agent.x = agent.homeX;
    agent.y = agent.homeY;
    agent.isWalking = false;
    agent.currentState = "typing";
  }
}

export function triggerAgentVictory(agentKey) {
  const key = agentKey ? agentKey.toUpperCase() : "ALICE";
  const agent = AGENTS[key];
  if (!agent) return;

  agent.status = "idle";
  agent.currentEmote = "✨";
  agent.emoteTimer = Date.now() + 5000;
  agent.speech = "Task completed successfully!";
}

export function updateAgentRealTimeStatus(subAgents) {
  if (!subAgents) return;
  for (const [key, data] of Object.entries(subAgents)) {
    if (AGENTS[key]) {
      const wasExecuting = AGENTS[key].status === "executing";
      AGENTS[key].status = data.status; // e.g., "executing", "idle"
      AGENTS[key].current_task = data.current_task || "";
      AGENTS[key].lastInteraction = Date.now();

      if (data.status === "executing") {
        AGENTS[key].burstTimer = Date.now() + 7000;
        if (!wasExecuting) {
          triggerAgentTaskSprint(key, data.current_task);
        }
      } else if (wasExecuting && data.status === "idle") {
        triggerAgentVictory(key);
      }
    }
  }
  sub_agent_statuses = subAgents;
}

// --- Active Execution Animation ---
function drawAgentActivityPulse(agent) {
  if (agent.burstTimer && Date.now() < agent.burstTimer) {
    const elapsed = (Date.now() - (agent.burstTimer - 7000)) / 1000;
    // Pulsing ring around the agent's head
    const pulseRadius = 8 + Math.sin(elapsed * 6) * 4;
    const pulseAlpha = 0.4 + Math.sin(elapsed * 4) * 0.3;
    ctx.strokeStyle = agent.status === "executing" ? "#00f0ff" : "#f59e0b"; // Cyan for executing, amber for active
    ctx.lineWidth = 1.5;
    ctx.globalAlpha = Math.max(0, pulseAlpha);
    ctx.beginPath();
    ctx.arc(agent.x, agent.y - 20, pulseRadius, 0, Math.PI * 2);
    ctx.stroke();
    ctx.globalAlpha = 1.0;

    // Rotating orbit sparkles around executing agent
    if (agent.status === "executing") {
      const orbitRadius = 14;
      for (let i = 0; i < 4; i++) {
        const angle = elapsed * 3 + (i * Math.PI) / 2;
        const sparkX = agent.x + Math.cos(angle) * orbitRadius;
        const sparkY = agent.y - 20 + Math.sin(angle) * orbitRadius;
        ctx.fillStyle = "#00f0ff";
        ctx.fillRect(sparkX, sparkY, 1, 1);
      }
    }
  }
}

function setupTopPillsInteraction() {
  document.querySelectorAll(".pixel-face-card").forEach((card) => {
    card.addEventListener("click", () => {
      const agentKey = card.getAttribute("data-agent");
      if (agentKey && AGENTS[agentKey]) {
        activeAgentKey = agentKey;
        document
          .querySelectorAll(".pixel-face-card")
          .forEach((c) => c.classList.remove("active"));
        card.classList.add("active");
        playSciFiSound("activate");
        triggerTownSpeech(agentKey, AGENTS[agentKey].speech);
        openAgentMissionDrawer(agentKey);
      }
    });
  });

  document.querySelectorAll(".pixel-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document
        .querySelectorAll(".pixel-tab")
        .forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      playSciFiSound("response");
    });
  });

  document.getElementById("pixel-btn-share")?.addEventListener("click", () => {
    navigator.clipboard.writeText(window.location.href);
    triggerTownSpeech(activeAgentKey, "Office link copied to clipboard!");
  });

  document.getElementById("pixel-btn-tasks")?.addEventListener("click", () => {
    triggerTownSpeech(activeAgentKey, "Reviewing active system task list.");
  });

  document.getElementById("pixel-btn-hire")?.addEventListener("click", () => {
    const modal = document.getElementById("modal-hire-agent");
    if (modal) modal.style.display = "flex";
  });

  document
    .getElementById("pixel-btn-refresh")
    ?.addEventListener("click", () => {
      simTime = 0;
      playSciFiSound("activate");
      triggerTownSpeech("ALICE", "Office simulation synchronized.");
    });

  document
    .getElementById("pixel-chat-toggle")
    ?.addEventListener("click", () => {
      const commModal = document.getElementById("modal-comm-hub");
      if (commModal) commModal.style.display = "flex";
    });
}

function setupKeyboardInteraction() {
  window.addEventListener("keydown", (e) => {
    if (e.key === "e" || e.key === "E") {
      // Don't trigger if user is typing in an input
      const tag = document.activeElement
        ? document.activeElement.tagName.toLowerCase()
        : "";
      if (tag === "input" || tag === "textarea") return;

      interactWithActiveAgent();
    }
  });

  if (canvas) {
    canvas.addEventListener("click", (e) => {
      const rect = canvas.getBoundingClientRect();
      const clickX = ((e.clientX - rect.left) / rect.width) * canvas.width;
      const clickY = ((e.clientY - rect.top) / rect.height) * canvas.height;

      // Check which agent was clicked
      for (const [key, ag] of Object.entries(AGENTS)) {
        const dist = Math.hypot(clickX - ag.x, clickY - ag.y);
        if (dist < 40) {
          activeAgentKey = key;
          document.querySelectorAll(".pixel-face-card").forEach((c) => {
            if (c.getAttribute("data-agent") === key) c.classList.add("active");
            else c.classList.remove("active");
          });
          interactWithActiveAgent();
          return;
        }
      }
      // If clicked near central workstation
      if (Math.hypot(clickX - 350, clickY - 260) < 60) {
        interactWithActiveAgent();
      }
    });
  }
}

function interactWithActiveAgent() {
  playSciFiSound("activate");
  const agent = AGENTS[activeAgentKey] || AGENTS.ALICE;
  const greetings = [
    `Ready for command, sir. What task should I execute?`,
    `Autonomous thread online. All systems nominal.`,
    `Awaiting next system instruction.`,
  ];
  const greeting = greetings[Math.floor(Math.random() * greetings.length)];
  triggerTownSpeech(activeAgentKey, greeting);
}

// =========================================================
// RENDER LOOP (PROCEDURAL RETRO PIXEL-ART OFFICE)
// =========================================================
function renderLoop() {
  simTime += 0.035;
  if (ctx) {
    // Update agent behaviors and states
    updateAgentBehaviors();
    updateAgentInteractions();

    drawOfficeFloor();
    drawFurniture();
    drawCharacters();
    drawInteractiveHUD();
    drawAmbientLightingAndWeather();
  }
  animationFrameId = requestAnimationFrame(renderLoop);
}

function drawAmbientLightingAndWeather() {
  if (!ctx || !canvas) return;
  const w = canvas.width;
  const h = canvas.height;
  const hour = new Date().getHours();

  let overlayColor = null;
  let isNight = false;

  if (hour >= 20 || hour < 6) {
    isNight = true;
    overlayColor = "rgba(4, 9, 26, 0.45)"; // Deep sci-fi nocturnal mood
  } else if (hour >= 17) {
    overlayColor = "rgba(45, 15, 30, 0.20)"; // Sunset violet warmth
  } else if (hour < 11) {
    overlayColor = "rgba(255, 210, 120, 0.08)"; // Golden morning radiance
  }

  if (overlayColor) {
    ctx.save();
    ctx.fillStyle = overlayColor;
    ctx.fillRect(0, 0, w, h);

    // If night, draw glowing warm light pools under computer screens, desk lamps, and War Room table
    if (isNight) {
      // 1. Dual Monitor Radiance Pools
      const monitorGlows = [
        { x: 140, y: 80, r: 42, color: "rgba(0, 243, 255, 0.24)" },
        { x: 450, y: 80, r: 46, color: "rgba(99, 102, 241, 0.24)" },
        { x: 200, y: 220, r: 42, color: "rgba(16, 185, 129, 0.24)" },
        { x: 520, y: 220, r: 46, color: "rgba(245, 158, 11, 0.24)" },
      ];

      monitorGlows.forEach((g) => {
        const rad = ctx.createRadialGradient(g.x, g.y, 4, g.x, g.y, g.r);
        rad.addColorStop(0, g.color);
        rad.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = rad;
        ctx.beginPath();
        ctx.arc(g.x, g.y, g.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // 2. Warm Amber Desk Lamp Cones (Bob, Carol, Alice, Dave)
      const deskLamps = [
        { x: 75, y: 65, color: "rgba(251, 191, 36, 0.28)", r: 48 }, // Bob
        { x: 205, y: 65, color: "rgba(251, 191, 36, 0.28)", r: 48 }, // Carol
        { x: 175, y: 245, color: "rgba(251, 191, 36, 0.30)", r: 54 }, // Alice
        { x: 450, y: 265, color: "rgba(251, 191, 36, 0.28)", r: 48 }, // Dave
      ];
      deskLamps.forEach((lamp) => {
        const rad = ctx.createRadialGradient(
          lamp.x,
          lamp.y,
          3,
          lamp.x,
          lamp.y,
          lamp.r,
        );
        rad.addColorStop(0, lamp.color);
        rad.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = rad;
        ctx.beginPath();
        ctx.arc(lamp.x, lamp.y, lamp.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // 3. Central War Room Holographic Ambient Aura
      const matrixGlow = ctx.createRadialGradient(361, 283, 6, 361, 283, 70);
      matrixGlow.addColorStop(0, "rgba(0, 240, 255, 0.32)");
      matrixGlow.addColorStop(0.5, "rgba(0, 240, 255, 0.12)");
      matrixGlow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = matrixGlow;
      ctx.beginPath();
      ctx.arc(361, 283, 70, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

function drawObservationWindows() {
  const hour = new Date().getHours();
  const isNight = hour >= 20 || hour < 6;
  const isSunset = hour >= 17 && hour < 20;

  // 3 Panoramic High Observation Windows along the upper office wall
  const windows = [
    { x: 125, y: 2, w: 90, h: 32 },
    { x: 250, y: 2, w: 90, h: 32 },
    { x: 375, y: 2, w: 90, h: 32 },
  ];

  windows.forEach((win, idx) => {
    ctx.save();
    // Window outer frame / sill
    ctx.fillStyle = "#090d16";
    ctx.fillRect(win.x - 2, win.y - 2, win.w + 4, win.h + 4);
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(win.x, win.y, win.w, win.h);

    // Sky clipping
    ctx.beginPath();
    ctx.rect(win.x + 2, win.y + 2, win.w - 4, win.h - 4);
    ctx.clip();

    if (isNight) {
      // Dark Cosmos Night Sky
      const skyGrad = ctx.createLinearGradient(
        win.x,
        win.y,
        win.x,
        win.y + win.h,
      );
      skyGrad.addColorStop(0, "#030712");
      skyGrad.addColorStop(1, "#0f172a");
      ctx.fillStyle = skyGrad;
      ctx.fillRect(win.x, win.y, win.w, win.h);

      // Twinkling stars
      const starSeeds = [
        { dx: 15, dy: 8, speed: 2.1, phase: 0 },
        { dx: 35, dy: 14, speed: 3.2, phase: 1.2 },
        { dx: 55, dy: 6, speed: 1.8, phase: 2.5 },
        { dx: 75, dy: 18, speed: 2.7, phase: 3.8 },
        { dx: 25, dy: 22, speed: 3.5, phase: 0.7 },
        { dx: 68, dy: 11, speed: 2.3, phase: 4.1 },
      ];
      starSeeds.forEach((s) => {
        const alpha = 0.35 + 0.65 * Math.sin(simTime * s.speed + s.phase + idx);
        ctx.fillStyle = `rgba(255, 255, 255, ${Math.max(0.1, alpha)})`;
        ctx.fillRect(win.x + s.dx, win.y + s.dy, 2, 2);
      });

      // Crescent Moon in middle window
      if (idx === 1) {
        const moonX = win.x + 65;
        const moonY = win.y + 11;
        ctx.fillStyle = "#fef08a";
        ctx.beginPath();
        ctx.arc(moonX, moonY, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#060d1d";
        ctx.beginPath();
        ctx.arc(moonX + 2.5, moonY - 1, 5, 0, Math.PI * 2);
        ctx.fill();
      }

      // Distant Cyberpunk Skyscrapers
      ctx.fillStyle = "#090d16";
      ctx.fillRect(win.x + 8, win.y + win.h - 14, 18, 14);
      ctx.fillRect(win.x + 32, win.y + win.h - 20, 22, 20);
      ctx.fillRect(win.x + 60, win.y + win.h - 12, 24, 12);
      // Skyline illuminated pixel lights
      ctx.fillStyle = "#00f0ff";
      ctx.fillRect(win.x + 12, win.y + win.h - 8, 2, 2);
      ctx.fillRect(win.x + 40, win.y + win.h - 14, 2, 2);
      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(win.x + 46, win.y + win.h - 10, 2, 2);
      ctx.fillRect(win.x + 70, win.y + win.h - 6, 2, 2);
    } else if (isSunset) {
      // Golden Hour / Cyberpunk Sunset
      const sunsetGrad = ctx.createLinearGradient(
        win.x,
        win.y,
        win.x,
        win.y + win.h,
      );
      sunsetGrad.addColorStop(0, "#831843"); // deep magenta
      sunsetGrad.addColorStop(0.5, "#f43f5e"); // rose
      sunsetGrad.addColorStop(1, "#fbbf24"); // amber glow
      ctx.fillStyle = sunsetGrad;
      ctx.fillRect(win.x, win.y, win.w, win.h);

      // Low setting sun
      if (idx === 1) {
        ctx.fillStyle = "rgba(254, 240, 138, 0.9)";
        ctx.beginPath();
        ctx.arc(win.x + 45, win.y + 22, 10, 0, Math.PI * 2);
        ctx.fill();
      }

      // Skyline silhouette
      ctx.fillStyle = "#1e1b4b";
      ctx.fillRect(win.x + 10, win.y + win.h - 12, 20, 12);
      ctx.fillRect(win.x + 36, win.y + win.h - 18, 26, 18);
      ctx.fillRect(win.x + 68, win.y + win.h - 10, 16, 10);
    } else {
      // Crisp Bright Blue Daytime Sky
      const dayGrad = ctx.createLinearGradient(
        win.x,
        win.y,
        win.x,
        win.y + win.h,
      );
      dayGrad.addColorStop(0, "#0284c7");
      dayGrad.addColorStop(1, "#7dd3fc");
      ctx.fillStyle = dayGrad;
      ctx.fillRect(win.x, win.y, win.w, win.h);

      // Pixel sun
      if (idx === 2) {
        ctx.fillStyle = "#fde047";
        ctx.beginPath();
        ctx.arc(win.x + 65, win.y + 10, 5, 0, Math.PI * 2);
        ctx.fill();
      }

      // Drifting fluffy pixel clouds
      const cloudOffset = ((simTime * 5 + idx * 40) % (win.w + 30)) - 20;
      ctx.fillStyle = "rgba(255, 255, 255, 0.85)";
      ctx.fillRect(win.x + cloudOffset, win.y + 8, 16, 5);
      ctx.fillRect(win.x + cloudOffset + 3, win.y + 5, 10, 4);

      // Crisp Modern Skyscrapers
      ctx.fillStyle = "#334155";
      ctx.fillRect(win.x + 6, win.y + win.h - 12, 18, 12);
      ctx.fillRect(win.x + 30, win.y + win.h - 18, 22, 18);
      ctx.fillRect(win.x + 58, win.y + win.h - 10, 26, 10);
      ctx.fillStyle = "#bae6fd";
      ctx.fillRect(win.x + 34, win.y + win.h - 14, 2, 2);
      ctx.fillRect(win.x + 42, win.y + win.h - 10, 2, 2);
    }

    // Glass glare diagonal sheen
    ctx.fillStyle = "rgba(255, 255, 255, 0.08)";
    ctx.beginPath();
    ctx.moveTo(win.x + 4, win.y + win.h - 2);
    ctx.lineTo(win.x + 24, win.y + 2);
    ctx.lineTo(win.x + 36, win.y + 2);
    ctx.lineTo(win.x + 16, win.y + win.h - 2);
    ctx.fill();

    // Window Mullion Frame Bars (Crossbars)
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(win.x + win.w / 2 - 1, win.y, 2, win.h);
    ctx.fillRect(win.x, win.y + win.h / 2 - 1, win.w, 2);

    ctx.restore();
  });
}

function drawOfficeFloor() {
  const w = canvas.width;
  const h = canvas.height;

  // Deep Slate/Navy Carpet Base
  ctx.fillStyle = "#1e2638";
  ctx.fillRect(0, 0, w, h);

  // Subtle Floor Seam Grid
  ctx.strokeStyle = "#253147";
  ctx.lineWidth = 1;
  const tileSize = 28;
  for (let x = 0; x < w; x += tileSize) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }
  for (let y = 0; y < h; y += tileSize) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  // Draw High Observation Windows (Scenic Day / Sunset / Night Skyline)
  drawObservationWindows();

  // Structural Walls Separating Rooms
  // Horizontal dividing wall
  drawPixelWall(15, 140, 670, 16);
  // Vertical dividing wall (lower rooms)
  drawPixelWall(375, 140, 16, 225);

  // Wooden Doors with Glass Viewport
  // Door 1 (into Executive suite)
  drawPixelDoor(250, 140, 28, 16);
  // Door 2 (into Lab)
  drawPixelDoor(510, 140, 28, 16);
}

function drawPixelWall(x, y, w, h) {
  // Shadow
  ctx.fillStyle = "#0c111a";
  ctx.fillRect(x + 2, y + 2, w, h);
  // Main Wall Body
  ctx.fillStyle = "#2c394f";
  ctx.fillRect(x, y, w, h);
  // Highlight top rim
  ctx.fillStyle = "#4a5d7c";
  ctx.fillRect(x, y, w, 3);
  // Wall Brick Details
  ctx.fillStyle = "#222c3d";
  for (let bx = x + 8; bx < x + w - 8; bx += 24) {
    ctx.fillRect(bx, y + 4, 12, h - 6);
  }
}

function drawPixelDoor(x, y, w, h) {
  // Wood frame
  ctx.fillStyle = "#b45309";
  ctx.fillRect(x, y, w, h);
  // Glass observation viewport
  ctx.fillStyle = "#38bdf8";
  ctx.fillRect(x + 5, y + 3, w - 10, h - 6);
  // Doorknob
  ctx.fillStyle = "#fde047";
  ctx.fillRect(x + w - 4, y + h / 2 - 1, 3, 3);
}

function drawComputerDesk(x, y, w, h, screenColor, isTyping) {
  // Desk surface
  ctx.fillStyle = "#334155";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#475569";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);

  // Dual LCD Monitors
  const monW = 26;
  const monH = 16;
  // Left Monitor
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x + 8, y + 6, monW, monH);
  ctx.fillStyle = screenColor;
  ctx.fillRect(x + 10, y + 8, monW - 4, monH - 4);
  // Code scan lines
  ctx.fillStyle = "#0369a1";
  ctx.fillRect(x + 12, y + 10, 16, 2);
  ctx.fillRect(x + 12, y + 14, 12, 2);

  // Right Monitor
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x + 38, y + 6, monW, monH);
  ctx.fillStyle = screenColor;
  ctx.fillRect(x + 40, y + 8, monW - 4, monH - 4);
  ctx.fillStyle = "#0369a1";
  ctx.fillRect(x + 42, y + 11, 14, 2);

  // Keyboard
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x + 20, y + 26, 28, 8);
  ctx.fillStyle = "#475569";
  ctx.fillRect(x + 22, y + 27, 24, 6);

  // Mouse & Paper
  ctx.fillStyle = "#64748b";
  ctx.fillRect(x + 52, y + 28, 5, 6);
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(x + 65, y + 15, 14, 18);
}

function drawCentralStation(x, y) {
  // ==========================================
  // FUTURISTIC WAR ROOM / CENTRAL SYNC MATRIX
  // ==========================================
  const tableW = 82;
  const tableH = 46;
  const centerX = x + tableW / 2;
  const centerY = y + tableH / 2;

  // 1. Table floor shadow
  ctx.fillStyle = "rgba(0, 0, 0, 0.45)";
  ctx.beginPath();
  ctx.ellipse(
    centerX + 2,
    centerY + 3,
    tableW / 2 + 2,
    tableH / 2 + 2,
    0,
    0,
    Math.PI * 2,
  );
  ctx.fill();

  // 2. Outer Neon Cyan Glowing Ring / Bezel
  ctx.strokeStyle = "#00f0ff";
  ctx.lineWidth = 2;
  ctx.fillStyle = "#0a1120";
  ctx.beginPath();
  ctx.ellipse(centerX, centerY, tableW / 2, tableH / 2, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // 3. Dark Polarized Glass Tabletop Inset
  ctx.fillStyle = "#162032";
  ctx.beginPath();
  ctx.ellipse(
    centerX,
    centerY,
    tableW / 2 - 4,
    tableH / 2 - 3,
    0,
    0,
    Math.PI * 2,
  );
  ctx.fill();

  // 4. Holographic Target Grid & Coordinate Circles
  ctx.strokeStyle = "rgba(0, 240, 255, 0.28)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x + 14, centerY);
  ctx.lineTo(x + tableW - 14, centerY);
  ctx.moveTo(centerX, y + 6);
  ctx.lineTo(centerX, y + tableH - 6);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(centerX, centerY, 15, 0, Math.PI * 2);
  ctx.stroke();

  // 5. Center Holographic Projector Pedestal
  ctx.fillStyle = "#0284c7";
  ctx.beginPath();
  ctx.arc(centerX, centerY, 7, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#38bdf8";
  ctx.beginPath();
  ctx.arc(centerX, centerY, 3, 0, Math.PI * 2);
  ctx.fill();

  // 6. Floating 3D Holographic Core Matrix Orb
  const orbY = centerY - 10 + Math.sin(simTime * 3) * 3;
  const orbGrad = ctx.createRadialGradient(centerX, orbY, 1, centerX, orbY, 7);
  orbGrad.addColorStop(0, "#ffffff");
  orbGrad.addColorStop(0.35, "#00f0ff");
  orbGrad.addColorStop(1, "rgba(0, 240, 255, 0)");
  ctx.fillStyle = orbGrad;
  ctx.beginPath();
  ctx.arc(centerX, orbY, 7, 0, Math.PI * 2);
  ctx.fill();

  // 7. Dynamic Orbital Rings around Floating Orb
  ctx.strokeStyle = "rgba(0, 240, 255, 0.75)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.ellipse(
    centerX,
    orbY,
    11,
    4 + Math.sin(simTime * 2.5) * 2,
    simTime * 1.5,
    0,
    Math.PI * 2,
  );
  ctx.stroke();

  // 8. Four Executive Swivel Chairs Positioned at the 4 Head Positions
  // North Chair (Alice)
  drawOfficeChair(centerX, y - 6, "#1e293b");
  // West Chair (Bob)
  drawOfficeChair(x - 6, centerY, "#1e293b");
  // East Chair (Carol)
  drawOfficeChair(x + tableW + 6, centerY, "#1e293b");
  // South Chair (Dave)
  drawOfficeChair(centerX, y + tableH + 6, "#1e293b");
}

function drawOfficeChair(x, y, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, 11, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#475569";
  ctx.beginPath();
  ctx.arc(x, y, 7, 0, Math.PI * 2);
  ctx.fill();
}

function drawPixelSofa(x, y, w, h) {
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x + 4, y + 4, w - 8, h - 8);
  // Cushions
  ctx.fillStyle = "#334155";
  ctx.fillRect(x + 8, y + 8, w - 16, h / 2 - 8);
  ctx.fillRect(x + 8, y + h / 2 + 2, w - 16, h / 2 - 10);
}

function drawWaterCooler(x, y) {
  // White Base
  ctx.fillStyle = "#e2e8f0";
  ctx.fillRect(x, y + 16, 18, 22);
  ctx.fillStyle = "#94a3b8";
  ctx.fillRect(x + 2, y + 18, 14, 18);

  // Dispenser taps
  ctx.fillStyle = "#3b82f6";
  ctx.fillRect(x + 4, y + 26, 3, 4);
  ctx.fillStyle = "#ef4444";
  ctx.fillRect(x + 11, y + 26, 3, 4);

  // Blue Water Jug
  ctx.fillStyle = "#0284c7";
  ctx.fillRect(x + 2, y, 14, 16);
  ctx.fillStyle = "#38bdf8";
  ctx.fillRect(x + 4, y + 2, 10, 12);

  // Animated rising air bubbles in jug
  const bubble1Y = y + 13 - ((simTime * 14) % 11);
  const bubble2Y = y + 12 - ((simTime * 10 + 6) % 9);
  ctx.fillStyle = "rgba(255, 255, 255, 0.85)";
  ctx.fillRect(x + 6, bubble1Y, 2, 2);
  ctx.fillRect(x + 10, bubble2Y, 1, 1);

  // Surface water ripple
  const ripple = Math.sin(simTime * 5) * 1.5;
  ctx.fillStyle = "#7dd3fc";
  ctx.fillRect(x + 4, y + 3, Math.max(2, 6 + ripple), 1);
}

function drawCoffeeCorner(x, y) {
  // Espresso maker wooden/metal counter
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x, y + 10, 26, 20);
  ctx.fillStyle = "#334155";
  ctx.fillRect(x + 2, y + 12, 22, 16);

  // Espresso machine body
  ctx.fillStyle = "#475569";
  ctx.fillRect(x + 4, y + 2, 18, 10);
  ctx.fillStyle = "#00f0ff";
  ctx.fillRect(x + 6, y + 4, 4, 2); // Digital display
  ctx.fillStyle = "#22c55e";
  ctx.fillRect(x + 15, y + 4, 2, 2); // Ready LED

  // Chrome portafilter & group head
  ctx.fillStyle = "#cbd5e1";
  ctx.fillRect(x + 10, y + 12, 6, 2);

  // Coffee cup with coffee inside
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(x + 10, y + 15, 6, 6);
  ctx.fillRect(x + 16, y + 16, 2, 3); // Cup handle
  ctx.fillStyle = "#78350f";
  ctx.fillRect(x + 11, y + 15, 4, 1);

  // Rising steam puffs
  const steam1Y = y + 13 - ((simTime * 9) % 13);
  const steam2Y = y + 12 - ((simTime * 7 + 5) % 11);
  const steamAlpha1 = Math.max(0, 1 - ((simTime * 9) % 13) / 13);
  const steamAlpha2 = Math.max(0, 1 - ((simTime * 7 + 5) % 11) / 11);

  ctx.fillStyle = `rgba(226, 232, 240, ${steamAlpha1 * 0.75})`;
  ctx.fillRect(x + 11 + Math.sin(simTime * 3.5) * 2, steam1Y, 2, 2);
  ctx.fillStyle = `rgba(226, 232, 240, ${steamAlpha2 * 0.65})`;
  ctx.fillRect(x + 13 - Math.sin(simTime * 4.5) * 2, steam2Y, 2, 2);
}

function drawPrinterTable(x, y, w, h) {
  ctx.fillStyle = "#334155";
  ctx.fillRect(x, y, w, h);
  // Printer unit
  ctx.fillStyle = "#e2e8f0";
  ctx.fillRect(x + 6, y + 4, w - 12, h - 10);
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x + 12, y + 10, w - 24, 4);
}

function drawCorkboard(x, y, w, h) {
  ctx.fillStyle = "#78350f";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#d97706";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);
  // Sticky Notes
  ctx.fillStyle = "#fde047";
  ctx.fillRect(x + 5, y + 5, 8, 8);
  ctx.fillStyle = "#f43f5e";
  ctx.fillRect(x + 16, y + 6, 7, 7);
  ctx.fillStyle = "#00f0ff";
  ctx.fillRect(x + 10, y + 15, 8, 6);
}

function drawPottedPlant(x, y) {
  // Pot
  ctx.fillStyle = "#78350f";
  ctx.fillRect(x + 4, y + 12, 12, 10);
  // Lush green leaves
  ctx.fillStyle = "#15803d";
  ctx.beginPath();
  ctx.arc(x + 10, y + 6, 9, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#22c55e";
  ctx.beginPath();
  ctx.arc(x + 8, y + 4, 6, 0, Math.PI * 2);
  ctx.fill();
}

function drawBookshelf(x, y, w, h) {
  ctx.fillStyle = "#451a03";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#78350f";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);
  // Book rows
  const colors = [
    "#ef4444",
    "#3b82f6",
    "#10b981",
    "#f59e0b",
    "#8b5cf6",
    "#ec4899",
    "#06b6d4",
  ];
  for (let bx = x + 6; bx < x + w - 10; bx += 8) {
    ctx.fillStyle = colors[(bx * 3) % colors.length];
    ctx.fillRect(bx, y + 6, 6, 12);
    ctx.fillStyle = colors[(bx * 7) % colors.length];
    ctx.fillRect(bx, y + 20, 6, 9);
  }
}

function drawToolRack(x, y, w, h) {
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#334155";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);
  // Toolboxes
  ctx.fillStyle = "#ef4444";
  ctx.fillRect(x + 6, y + 6, 22, 12);
  ctx.fillStyle = "#3b82f6";
  ctx.fillRect(x + 32, y + 6, 18, 12);
  ctx.fillStyle = "#f59e0b";
  ctx.fillRect(x + 14, y + 22, 26, 14);
}

function drawLabWorkbench(x, y, w, h) {
  ctx.fillStyle = "#475569";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#64748b";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);

  // Oscilloscope screen
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x + 8, y + 6, 26, 18);
  ctx.fillStyle = "#022c22";
  ctx.fillRect(x + 10, y + 8, 22, 14);

  // Dynamic animated green sine wave on screen
  ctx.fillStyle = "#22c55e";
  for (let i = 0; i < 20; i += 2) {
    const waveY = Math.sin(simTime * 7 + i * 0.45) * 4;
    ctx.fillRect(x + 11 + i, y + 15 + waveY, 2, 1);
  }
}

function drawServerRack(x, y, w, h) {
  // Tall enterprise server rack
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x + 2, y + 2, w - 4, h - 4);

  // Server blade slots
  for (let rowY = y + 5; rowY < y + h - 8; rowY += 7) {
    ctx.fillStyle = "#334155";
    ctx.fillRect(x + 4, rowY, w - 8, 5);

    // Blinking activity LEDs
    for (let led = 0; led < 3; led++) {
      const isLit = Math.sin(simTime * 8 + rowY * 3 + led * 1.5) > 0.1;
      ctx.fillStyle = isLit ? (led === 2 ? "#f59e0b" : "#22c55e") : "#064e3b";
      ctx.fillRect(x + w - 16 + led * 4, rowY + 1.5, 2, 2);
    }
  }
}

function drawRollingToolCart(x, y, w, h) {
  ctx.fillStyle = "#0284c7";
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = "#38bdf8";
  ctx.fillRect(x + 3, y + 3, w - 6, h - 6);

  // Black Scissors/Cutters emblem on front
  ctx.fillStyle = "#0f172a";
  const cx = x + w / 2;
  const cy = y + h / 2;
  ctx.fillRect(cx - 6, cy - 6, 4, 4);
  ctx.fillRect(cx + 2, cy - 6, 4, 4);
  ctx.fillRect(cx - 2, cy - 2, 4, 10);
  ctx.fillRect(cx - 6, cy + 4, 12, 3);
}

function drawBubblingVat(cx, cy, r) {
  // Vat metal rim
  ctx.fillStyle = "#0f172a";
  ctx.beginPath();
  ctx.arc(cx, cy, r + 4, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = "#334155";
  ctx.beginPath();
  ctx.arc(cx, cy, r + 1, 0, Math.PI * 2);
  ctx.fill();

  // Toxic Green Glowing Liquid
  ctx.fillStyle = "#15803d";
  ctx.beginPath();
  ctx.arc(cx, cy, r - 2, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = "#22c55e";
  ctx.beginPath();
  ctx.arc(cx, cy, r - 5, 0, Math.PI * 2);
  ctx.fill();

  // Animated bubbling particles
  const b1 = Math.sin(simTime * 4) * 5;
  const b2 = Math.cos(simTime * 3) * 6;
  ctx.fillStyle = "#86efac";
  ctx.beginPath();
  ctx.arc(cx + b1, cy + b2, 3, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(cx - b2, cy - b1, 2.5, 0, Math.PI * 2);
  ctx.fill();
}

function drawTechDroid(x, y) {
  // Little cyber droid in lab corner
  ctx.fillStyle = "#0284c7";
  ctx.fillRect(x, y, 16, 20);
  ctx.fillStyle = "#38bdf8";
  ctx.fillRect(x + 2, y + 4, 12, 6);
  ctx.fillStyle = "#f43f5e";
  ctx.fillRect(x + 6, y + 6, 4, 2);
}

// =========================================================
// CHARACTERS & ANIMATED SPRITES
// =========================================================
function drawCharacters() {
  // 1. Bob (Developer Bullpen)
  drawPixelHuman(AGENTS.BOB, false);

  // 2. Carol (Bullpen with animated Zzz bubble)
  drawPixelHuman(AGENTS.CAROL, true);

  // 3. Alice (Executive Office)
  drawPixelHuman(AGENTS.ALICE, false);

  // 4. Dave (Lab)
  drawPixelHuman(AGENTS.DAVE, false);
}

function drawPixelHuman(agent, showZzz) {
  const x = Math.round(agent.x);
  const y = Math.round(agent.y);

  // Dynamic NPC Active Task Spotlight & Laser Trace
  if (agent.burstTimer && Date.now() < agent.burstTimer) {
    // Glowing pulsating cyber spotlight under chair
    const r = 16 + Math.sin(simTime * 8) * 3;
    ctx.strokeStyle = "#00f0ff";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.ellipse(x, y + 8, r, r * 0.5, 0, 0, Math.PI * 2);
    ctx.stroke();

    // Laser connection line from main console
    ctx.strokeStyle = "rgba(0, 240, 255, 0.4)";
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(356, 275);
    ctx.lineTo(x, y);
    ctx.stroke();
    ctx.setLineDash([]);

    // Active Task badge above head
    ctx.fillStyle = "#10b981";
    ctx.font = "bold 8px monospace";
    ctx.textAlign = "center";
    ctx.fillText("⚡ ACTIVE", x, y - 28);
  }

  // Determine expression based on state and mood
  const expression = getAgentExpression(agent);
  const pose = getAgentPose(agent);

  // Draw active execution pulse animation
  drawAgentActivityPulse(agent);

  const isWalking = agent.isWalking;
  const isAwayFromDesk =
    Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY) > 5;
  const bounce = isWalking
    ? Math.abs(Math.sin((agent.walkCycle || 0) * 6)) * 2
    : 0;
  const legSwing = isWalking ? Math.sin((agent.walkCycle || 0) * 6) * 3.5 : 0;

  // Head with potential movement and bounce
  const headX = x + expression.headOffsetX;
  const headY = y + expression.headOffsetY - 16 - bounce;

  // Floating Emote Bubble above head
  drawPixelEmoteBubble(agent, x, headY - 6);

  // Draw legs if walking or away from desk standing
  if (isWalking || isAwayFromDesk) {
    // Trousers
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(x - 4, y + 4 - bounce, 3, 6 + (isWalking ? legSwing : 0));
    ctx.fillRect(x + 1, y + 4 - bounce, 3, 6 - (isWalking ? legSwing : 0));
    // Shoes
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(x - 5, y + 10 - bounce + (isWalking ? legSwing : 0), 4, 2);
    ctx.fillRect(x, y + 10 - bounce - (isWalking ? legSwing : 0), 4, 2);
  }

  // Torso / Shirt with pose adjustment and clothing details
  const torsoY = y + pose.torsoOffset - 7 - bounce;
  ctx.fillStyle = agent.shirtColor;
  ctx.fillRect(x - 6, torsoY, 12, 11);
  drawAgentClothingDetails(x - 6, torsoY, 12, 11, agent);

  // Head
  ctx.fillStyle = agent.skinColor;
  ctx.fillRect(headX - 5, headY, 10, 9);

  // Hair with style variations
  drawAgentHair(headX - 6, headY - 4, 12, 6, agent.hairColor, agent);

  // Eyes with facing direction
  const eyeDir = agent.facing === -1 ? -1 : agent.facing === 1 ? 1 : 0;
  drawAgentEyes(headX - 3 + eyeDir, headY - 3, agent);

  // Hands: walking swing, holding drink/tool at POI, or desk keyboard gestures
  if (isWalking) {
    ctx.fillStyle = agent.skinColor;
    ctx.fillRect(x - 8, torsoY + 4 - legSwing * 0.7, 3, 3);
    ctx.fillRect(x + 5, torsoY + 4 + legSwing * 0.7, 3, 3);
  } else if (isAwayFromDesk) {
    ctx.fillStyle = agent.skinColor;
    ctx.fillRect(x - 7, torsoY + 4, 3, 3);
    ctx.fillRect(x + 4, torsoY + 4, 3, 3);
    if (agent.currentEmote === "☕") {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(x + 5, torsoY + 3, 4, 4);
      ctx.fillRect(x + 9, torsoY + 4, 1, 2);
    } else if (agent.currentEmote === "💧") {
      ctx.fillStyle = "#38bdf8";
      ctx.fillRect(x + 5, torsoY + 3, 4, 4);
    }
  } else {
    // Seated at desk with typing/monitoring gestures
    const handAnimation = getHandAnimation(agent);
    drawAgentHands(
      x - 8,
      y + 2 + handAnimation.left,
      x + 5,
      y + 2 - handAnimation.right,
      agent,
    );
  }

  // Agent Name Tag below desk with enhanced info on hover/interaction
  ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
  ctx.fillRect(x - 14, y + 14, 28, 11);
  ctx.strokeStyle = "rgba(255, 255, 255, 0.15)";
  ctx.strokeRect(x - 14, y + 14, 28, 11);
  ctx.fillStyle = "#e2e8f0";
  ctx.font = "8px monospace";
  ctx.textAlign = "center";
  ctx.fillText(agent.name, x, y + 22);

  // Show expertise indicator when agent is active/interacted with
  if (
    agent === AGENTS[activeAgentKey] ||
    agent.lastInteraction > Date.now() - 10000
  ) {
    ctx.fillStyle = "#00f0ff";
    ctx.font = "6px monospace";
    ctx.fillText(agent.expertise[0], x, y + 30);
  }

  // Mood indicator (small colored dot)
  drawMoodIndicator(agent, x, y);

  // Backstory hint on special interaction
  if (agent === AGENTS[activeAgentKey] && Math.random() < 0.1) {
    // Occasionally show backstory hint in speech when actively viewing
    if (agent.backstory && Math.random() < 0.3) {
      // Don't override current speech, but occasionally augment it
      const backstoryHint = getBackstoryHint(agent);
      if (backstoryHint && Math.random() < 0.2) {
        // 20% chance to show hint
        agent.speech = backstoryHint;
      }
    }
  }
}

// Enhanced helper functions for detailed visuals
function drawAgentHair(x, y, width, height, color, agent) {
  ctx.fillStyle = color;
  ctx.fillRect(x, y, width, height);

  // Add hair style details based on agent personality
  if (agent.name === "ALICE") {
    // Alice's professional, neat hair
    ctx.fillStyle = "#5b370a"; // Darker shade for depth
    ctx.fillRect(x + 2, y + 1, 2, 2);
    ctx.fillRect(x + 8, y + 1, 2, 2);
  } else if (agent.name === "BOB") {
    // Bob's messy, practical hair
    ctx.fillStyle = "#232d38"; // Darker strands
    ctx.fillRect(x + 1, y + 2, 1, 1);
    ctx.fillRect(x + 4, y + 1, 1, 1);
    ctx.fillRect(x + 7, y + 3, 1, 1);
    ctx.fillRect(x + 10, y + 2, 1, 1);
  } else if (agent.name === "CAROL") {
    // Carol's vibrant, energetic hair
    ctx.fillStyle = "#8c0e0f"; // Darker red for depth
    ctx.fillRect(x + 3, y + 1, 2, 2);
    ctx.fillRect(x + 7, y + 2, 1, 1);
  } else if (agent.name === "DAVE") {
    // Dave's sharp, intense hair
    ctx.fillStyle = "#0f172a"; // Very dark
    ctx.fillRect(x + 2, y, 2, 2);
    ctx.fillRect(x + 8, y + 1, 2, 2);
  }
}

function drawAgentEyes(x, y, agent) {
  // Base eyes
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(x, y, 2, 2);
  ctx.fillRect(x + 3, y, 2, 2);

  // Eye expressions based on mood and state
  if (agent.mood === "energetic" || agent.currentState === "collaborating") {
    // Bright, engaged eyes
    ctx.fillStyle = "#ffff00";
    ctx.fillRect(x + 1, y + 1, 1, 1);
    ctx.fillRect(x + 4, y + 1, 1, 1);
  } else if (agent.mood === "thoughtful" || agent.currentState === "thinking") {
    // Focused, intense gaze
    ctx.fillStyle = "#00ffff";
    ctx.fillRect(x, y, 1, 1);
    ctx.fillRect(x + 3, y, 1, 1);
  } else if (agent.mood === "tired") {
    // Half-lidded, tired eyes
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(x, y + 1, 2, 1);
    ctx.fillRect(x + 3, y + 1, 2, 1);
  } else if (agent.mood === "vigilant" || agent.currentState === "monitoring") {
    // Alert, scanning eyes
    const scanOffset = Math.sin(simTime * 5) * 0.5;
    ctx.fillStyle = "#ff00ff";
    ctx.fillRect(x + scanOffset, y + scanOffset, 1, 1);
    ctx.fillRect(x + 3 - scanOffset, y + scanOffset, 1, 1);
  } else if (agent.mood === "playful") {
    // Playful, sparkling eyes
    const sparkle = Math.sin(simTime * 8) > 0;
    ctx.fillStyle = sparkle ? "#ffffff" : "#0f172a";
    ctx.fillRect(x + 1, y + 1, 1, 1);
    ctx.fillRect(x + 4, y + 1, 1, 1);
  }
}

function drawAgentClothingDetails(x, y, width, height, agent) {
  // Clothing details based on role and personality
  if (agent.name === "ALICE") {
    // Executive style - subtle pattern
    ctx.fillStyle = "#152a5a"; // Darker blue for stripes
    ctx.fillRect(x + 2, y + 2, 2, 2);
    ctx.fillRect(x + 8, y + 6, 2, 2);
  } else if (agent.name === "BOB") {
    // Dev style - geeky t-shirt detail
    ctx.fillStyle = "#ffffff"; // White for logo
    ctx.fillRect(x + 4, y + 3, 4, 2);
    ctx.fillStyle = "#ff0000"; // Red for logo accent
    ctx.fillRect(x + 5, y + 4, 2, 1);
  } else if (agent.name === "CAROL") {
    // Mobile tech - utility vest detail
    ctx.fillStyle = "#b91c1c"; // Darker red for pockets
    ctx.fillRect(x + 2, y + 2, 3, 3);
    ctx.fillRect(x + 7, y + 2, 3, 3);
  } else if (agent.name === "DAVE") {
    // Security tactical - gear detail
    ctx.fillStyle = "#000000"; // Black for tactical gear
    ctx.fillRect(x + 2, y + 2, 2, 2);
    ctx.fillRect(x + 8, y + 2, 2, 2);
    ctx.fillStyle = "#ff0000"; // Red for alert indicator
    ctx.fillRect(x + 5, y, 2, 2);
  }
}

function drawAgentHands(leftX, leftY, rightX, rightY, agent) {
  // Left hand
  ctx.fillStyle = agent.skinColor;
  ctx.fillRect(leftX, leftY, 3, 3);

  // Right hand
  ctx.fillRect(rightX, rightY, 3, 3);

  // Hand gestures based on state
  if (agent.currentState === "typing") {
    // Typing motion - already handled in getHandAnimation
  } else if (agent.currentState === "thinking") {
    // Chin rest gesture (left hand)
    ctx.fillRect(leftX - 1, leftY - 2, 2, 2);
  } else if (agent.currentState === "collaborating") {
    // Open palm gesture (right hand)
    ctx.fillStyle = agent.skinColor;
    ctx.fillRect(rightX - 1, rightY - 1, 5, 5);
  } else if (
    agent.currentState === "debugging" ||
    agent.currentState === "analyzing"
  ) {
    // Pointing gesture
    ctx.fillStyle = "#00f0ff"; // cyan for "laser pointer"
    ctx.fillRect(rightX + 3, rightY - 1, 1, 2);
  }
}

// Enhanced getAgentPose with more varied poses
function getAgentPose(agent) {
  // Pose adjustments based on state
  const poses = {
    typing: { torsoOffset: 0, lean: 0 },
    reading: { torsoOffset: -2, lean: -0.5 },
    thinking: { torsoOffset: 0, lean: -0.3 },
    reviewing: { torsoOffset: 0, lean: 0.2 },
    debugging: { torsoOffset: 1, lean: 0.4 },
    monitoring: { torsoOffset: 0, lean: 0.0 },
    analyzing: { torsoOffset: -1, lean: -0.2 },
    investigating: { torsoOffset: 0, lean: -0.1 },
    reporting: { torsoOffset: -2, lean: -0.3 },
    collaborating: {
      torsoOffset: Math.sin(simTime * 2) * 1,
      lean: Math.sin(simTime * 3) * 0.5,
    },
    idle: {
      torsoOffset: Math.sin(simTime * 1.5) * 0.5,
      lean: Math.sin(simTime * 1) * 0.3,
    },
    sleeping: { torsoOffset: 2, lean: 0 },
  };

  return poses[agent.currentState] || poses.typing;
}

// Enhanced getHandAnimation with more gestures
function getHandAnimation(agent) {
  // Different hand animations based on state
  const animations = {
    typing: {
      left: Math.sin(simTime * 8) * 1.5,
      right: Math.sin(simTime * 8) * 1.5,
    },
    reading: {
      left: Math.sin(simTime * 2) * 0.5,
      right: Math.sin(simTime * 2) * 0.5,
    },
    thinking: {
      left: Math.sin(simTime * 3) * 1,
      right: Math.sin(simTime * 3) * 1,
    },
    reviewing: {
      left: Math.sin(simTime * 4) * 0.5,
      right: Math.sin(simTime * 4) * 0.5,
    },
    debugging: {
      left: Math.sin(simTime * 5) * 1,
      right: Math.sin(simTime * 5) * 1,
    },
    monitoring: {
      left: Math.sin(simTime * 3) * 0.5,
      right: Math.sin(simTime * 3) * 0.5,
    },
    analyzing: {
      left: Math.sin(simTime * 4) * 0.5,
      right: Math.sin(simTime * 4) * 0.5,
    },
    investigating: {
      left: Math.sin(simTime * 3) * 0.5,
      right: Math.sin(simTime * 3) * 0.5,
    },
    reporting: {
      left: Math.sin(simTime * 2) * 0.5,
      right: Math.sin(simTime * 2) * 0.5,
    },
    collaborating: {
      left: Math.sin(simTime * 3) * 1,
      right: Math.sin(simTime * 3) * 1,
    },
    idle: {
      left: Math.sin(simTime * 1) * 0.5,
      right: Math.sin(simTime * 1) * 0.5,
    },
    sleeping: {
      left: 0,
      right: 0,
    },
  };

  return animations[agent.currentState] || animations.typing;
}

// Helper function to get backstory hints
function getBackstoryHint(agent) {
  if (!agent.backstory) return null;

  const hints = [
    `Fun fact: ${agent.backstory.split(".")[0]}.`,
    `Did you know? ${agent.backstory.split(".")[0]} ${agent.expertise[0]} enthusiast.`,
    `Background: ${agent.expertise.join(" & ")}.`,
    `Specialty: ${agent.expertise[Math.floor(Math.random() * agent.expertise.length)]}.`,
  ];

  return hints[Math.floor(Math.random() * hints.length)];
}

// Helper functions for enhanced visuals
function getAgentExpression(agent) {
  // Base expressions
  const expressions = {
    focused: { headOffsetX: 0, headOffsetY: 0, eyeOffset: 0 },
    energetic: {
      headOffsetX: Math.sin(simTime * 2) * 1,
      headOffsetY: -1,
      eyeOffset: Math.sin(simTime * 3) * 0.5,
    },
    thoughtful: { headOffsetX: -1, headOffsetY: 0, eyeOffset: -0.5 },
    tired: { headOffsetX: 0, headOffsetY: 1, eyeOffset: 0.5 },
    vigilant: {
      headOffsetX: Math.sin(simTime * 1.5) * 0.5,
      headOffsetY: -0.5,
      eyeOffset: Math.sin(simTime * 2) * 0.3,
    },
    playful: {
      headOffsetX: Math.sin(simTime * 2.5) * 1,
      headOffsetY: Math.sin(simTime * 1.5) * 0.5,
      eyeOffset: Math.sin(simTime * 4) * 0.5,
    },
  };

  // State-based modifications
  const stateMods = {
    typing: { eyeOffset: 0 },
    reading: { headOffsetY: -1 },
    thinking: { headOffsetX: -1, eyeOffset: -1 },
    reviewing: { headOffsetX: 1 },
    debugging: { eyeOffset: Math.sin(simTime * 4) * 0.5 },
    monitoring: { headOffsetY: -0.5 },
    analyzing: { headOffsetX: 0.5, eyeOffset: 0.5 },
    investigating: { headOffsetX: -0.5, eyeOffset: -0.5 },
    reporting: { headOffsetY: -1 },
    collaborating: {
      headOffsetX: Math.sin(simTime * 3) * 1,
      eyeOffset: Math.sin(simTime * 2) * 0.5,
    },
    idle: {
      headOffsetX: Math.sin(simTime * 0.5) * 0.5,
      headOffsetY: Math.sin(simTime * 0.3) * 0.5,
    },
  };

  // Visual acknowledgement - look at nearby agents
  let lookOffsetX = 0;
  let lookOffsetY = 0;
  if (agent.lookingAt) {
    const targetAgent = Object.values(AGENTS).find(
      (a) => a.name === agent.lookingAt,
    );
    if (targetAgent) {
      const dx = targetAgent.x - agent.x;
      const dy = targetAgent.y - agent.y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      if (distance > 0) {
        // Avoid division by zero
        // Normalize and scale the look direction
        const lookStrength = Math.min(1, 50 / distance); // Stronger when closer
        lookOffsetX = (dx / distance) * lookStrength * 2;
        lookOffsetY = (dy / distance) * lookStrength * 2;
      }
    }
  }

  const baseExpr = expressions[agent.mood] || expressions.focused;
  const stateMod = stateMods[agent.currentState] || {};

  return {
    headOffsetX:
      baseExpr.headOffsetX + (stateMod.headOffsetX || 0) + lookOffsetX,
    headOffsetY:
      baseExpr.headOffsetY + (stateMod.headOffsetY || 0) + lookOffsetY,
    eyeOffset: baseExpr.eyeOffset + (stateMod.eyeOffset || 0),
  };
}

function drawMoodIndicator(agent, x, y) {
  // Small colored dot indicating mood
  const moodColors = {
    focused: "#00f0ff",
    energetic: "#00ff88",
    thoughtful: "#ffaa00",
    tired: "#888888",
    vigilant: "#ff0088",
    playful: "#ff00ff",
  };

  const color = moodColors[agent.mood] || "#ffffff";
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x + 12, y - 20, 2, 0, Math.PI * 2);
  ctx.fill();
}

// =========================================================
// AGENT-SPECIFIC ENVIRONMENTAL DETAILS
// =========================================================

function drawAgentDeskDetails(agent, deskX, deskY, deskW, deskH) {
  // Add personalized desk items based on agent role and personality
  if (agent.name === "ALICE") {
    // Executive desk: strategic documents, coffee mug, family photo
    ctx.fillStyle = "#fde047"; // Gold pen
    ctx.fillRect(deskX + 5, deskY + 8, 2, 4);
    ctx.fillStyle = "#1e3a8a"; // Blue folder
    ctx.fillRect(deskX + deskW - 8, deskY + 5, 5, 6);
    ctx.fillStyle = "#854d0e"; // Coffee mug
    ctx.fillRect(deskX + 8, deskY + 15, 4, 4);
    ctx.fillStyle = "#ef4444"; // Red accent
    ctx.fillRect(deskX + 14, deskY + 16, 2, 2);
  } else if (agent.name === "BOB") {
    // Dev desk: terminal window, energy drink, rubber duck
    ctx.fillStyle = "#00f0ff"; // Terminal glow
    ctx.fillRect(deskX + 5, deskY + 8, 8, 4);
    ctx.fillStyle = "#22c55e"; // Energy drink
    ctx.fillRect(deskX + deskW - 6, deskY + 8, 3, 6);
    ctx.fillStyle = "#fbbf24"; // Rubber duck
    ctx.fillRect(deskX + 12, deskY + 12, 3, 3);
    ctx.fillStyle = "#ef4444"; // Duck beak
    ctx.fillRect(deskX + 14, deskY + 13, 1, 1);
  } else if (agent.name === "CAROL") {
    // Mobile desk: phone, charging cable, multimeter
    ctx.fillStyle = "#dc2626"; // Phone
    ctx.fillRect(deskX + 5, deskY + 8, 4, 6);
    ctx.fillStyle = "#00f0ff"; // Charging cable
    ctx.fillRect(deskX + 10, deskY + 10, 6, 1);
    ctx.fillStyle = "#fde047"; // Multimeter
    ctx.fillRect(deskX + deskW - 8, deskY + 10, 6, 4);
  } else if (agent.name === "DAVE") {
    // Security desk: threat map, encrypted drive, badge
    ctx.fillStyle = "#7c3aed"; // Threat map
    ctx.fillRect(deskX + 5, deskY + 8, 6, 5);
    ctx.fillStyle = "#000000"; // Encrypted drive
    ctx.fillRect(deskX + deskW - 6, deskY + 8, 4, 3);
    ctx.fillStyle = "#ff0000"; // Red alert light
    ctx.fillRect(deskX + 12, deskY + 5, 2, 2);
  }
}

// Enhance furniture drawing to include agent-specific details
function drawFurniture() {
  // ==========================================
  // 1. UPPER DEV BULLPEN
  // ==========================================
  // Wall Air Conditioner
  drawPixelRect(35, 18, 55, 18, "#64748b", "#94a3b8");
  ctx.fillStyle = "#334155";
  for (let i = 23; i < 34; i += 4) ctx.fillRect(40, i, 45, 2);

  // Wall Bookshelves
  drawBookshelf(480, 18, 110, 32);

  // Desk Row 1 (Bob's Station)
  drawComputerDesk(60, 50, 110, 45, "#00f0ff", true);
  drawAgentDeskDetails(AGENTS.BOB, 60, 50, 110, 45);

  // Desk Row 2 (Carol's Station with sleep bubble)
  drawComputerDesk(190, 50, 110, 45, "#38bdf8", false);
  drawAgentDeskDetails(AGENTS.CAROL, 190, 50, 110, 45);

  // Desk Row 3 (Generic)
  drawComputerDesk(320, 50, 95, 45, "#60a5fa", false);

  // Swivel Chairs behind desks
  drawOfficeChair(105, 98, "#1e293b");
  drawOfficeChair(235, 98, "#1e293b");
  drawOfficeChair(355, 98, "#1e293b");

  // ==========================================
  // 2. BOTTOM-LEFT EXECUTIVE SUITE (Alice)
  // ==========================================
  // Plush Sofa
  drawPixelSofa(35, 205, 60, 68);

  // Water Cooler Dispenser
  drawWaterCooler(220, 175);

  // Espresso Coffee Corner in Central Break Area
  drawCoffeeCorner(335, 175);

  // Coffee table with scanner/printer
  drawPrinterTable(45, 295, 45, 34);

  // Corkboard with sticky notes
  drawCorkboard(290, 168, 38, 25);

  // Executive Corner Desk
  drawComputerDesk(160, 230, 95, 48, "#00f0ff", true);
  drawAgentDeskDetails(AGENTS.ALICE, 160, 230, 95, 48);
  drawOfficeChair(195, 280, "#1e293b");

  // Potted Ficus Plants
  drawPottedPlant(35, 335);
  drawPottedPlant(280, 290);
  drawPottedPlant(340, 165);

  // ==========================================
  // 3. CENTRAL WORKSTATION (Press E Station)
  // ==========================================
  drawCentralStation(320, 260);

  // ==========================================
  // 4. BOTTOM-RIGHT TECH LAB / WORKSHOP
  // ==========================================
  // Metal Tool Storage Rack on wall
  drawToolRack(420, 175, 75, 42);

  // Enterprise Blinking Server Rack
  drawServerRack(505, 175, 52, 42);

  // High Lab Workbenches
  drawLabWorkbench(430, 250, 85, 38);

  // Rolling Medical/Science Tool Cart with Scissors Icon
  drawRollingToolCart(395, 310, 48, 52);

  // Green Bubbling Toxic Vat / Cauldron
  drawBubblingVat(580, 315, 22);

  // Tech Drone Droid
  drawTechDroid(605, 220);

  // Dave's Lab Desk Details
  drawAgentDeskDetails(AGENTS.DAVE, 430, 250, 85, 38);
}

// =========================================================
// INTERACTIVE HUD: BOUNCING YELLOW ARROW & "PRESS E"
// =========================================================
function drawInteractiveHUD() {
  // Arrow pointing at Central Developer Station
  const arrowX = 356;
  const arrowY = 275 + Math.sin(simTime * 5) * 4;

  // Pixel Yellow Down Arrow
  ctx.fillStyle = "#eab308";
  ctx.beginPath();
  ctx.moveTo(arrowX, arrowY + 8);
  ctx.lineTo(arrowX - 6, arrowY);
  ctx.lineTo(arrowX + 6, arrowY);
  ctx.closePath();
  ctx.fill();
  ctx.fillRect(arrowX - 2, arrowY - 6, 4, 6);

  // Retro "Press E" Text with dark outline
  ctx.font = "bold 11px monospace";
  ctx.textAlign = "left";
  ctx.fillStyle = "#090d16";
  ctx.fillText("Press E", arrowX + 13, arrowY + 4);
  ctx.fillStyle = "#facc15";
  ctx.fillText("Press E", arrowX + 12, arrowY + 3);
}

function drawPixelRect(x, y, w, h, bg, border) {
  ctx.fillStyle = bg;
  ctx.fillRect(x, y, w, h);
  if (border) {
    ctx.strokeStyle = border;
    ctx.lineWidth = 1;
    ctx.strokeRect(x, y, w, h);
  }
}

// =========================================================
// ENHANCED SPEECH & DIALOGUE SYSTEM
// =========================================================

// Enhanced speech system with contextual responses and dialogue tracking
const DIALOGUE_STATE = {
  lastGlobalUpdate: 0,
  recentTopics: [],
  agentConversations: {}, // Track conversations between agents
};

// Contextual speech pools for different situations
const SITUATIONAL_SPEECH = {
  morning: [
    "Good morning, team. Systems check complete.",
    "Starting the day with a fresh pot of coffee.",
    "Overnight reports are ready for review.",
    "Let's see what we missed while offline.",
    "Boot sequence finished. All systems nominal.",
  ],
  afternoon: [
    "Afternoon sync in progress.",
    "Post-lunch code review session starting.",
    "Checking afternoon performance metrics.",
    "Energy levels stable. Ready for deep work.",
    "Midday systems check complete.",
  ],
  evening: [
    "Wrapping up for the day.",
    "Evening backup procedures initiated.",
    "Finalizing today's work logs.",
    "Preparing shutdown sequence.",
    "Day complete. Standing by for overnight monitoring.",
  ],
  alert: [
    "Alert status: Investigating anomaly.",
    "Security protocol engaged. Monitoring closely.",
    "Potential threat detected. Running diagnostics.",
    "Alert level elevated. Initiating countermeasures.",
    "Situation under control. Continuing surveillance.",
  ],
  collaborative: [
    "Let's combine our expertise on this.",
    "Your perspective would be valuable here.",
    "Sharing insights from my analysis.",
    "Coordinating approach with the team.",
    "Pooling resources for better results.",
  ],
  grateful: [
    "Thanks for the help on that.",
    "Appreciate your assistance earlier.",
    "Your input made a real difference.",
    "Grateful for the teamwork today.",
    "Couldn't have done it without you.",
  ],
};

// Time-based speech context
function getTimeOfDayContext() {
  const hour = new Date().getHours();
  if (hour >= 6 && hour < 12) return "morning";
  if (hour >= 12 && hour < 18) return "afternoon";
  if (hour >= 18 && hour < 22) return "evening";
  return "night";
}

// Enhanced triggerTownSpeech with contextual awareness
export function triggerTownSpeech(agentKey, text, context = null) {
  const overlay = document.getElementById("speech-bubbles-overlay");
  if (!overlay || !canvas) return;

  const key = agentKey ? agentKey.toUpperCase() : "ALICE";
  const agent = AGENTS[key] || AGENTS.ALICE;

  // Activate dynamic NPC visual actions & burst timer
  agent.burstTimer = Date.now() + 6500;
  agent.lastInteraction = Date.now();
  if (agent.currentState === "sleeping") {
    agent.currentState = "typing";
  }

  // Add contextual flavor if no specific text provided
  if (!text || text.trim() === "") {
    text = getContextualSpeech(agent, context);
  }

  // Calculate position in viewport
  const rect = canvas.getBoundingClientRect();
  const scaleX = rect.width / canvas.width;
  const scaleY = rect.height / canvas.height;
  const posX = agent.x * scaleX;
  const posY = (agent.y - 25) * scaleY;

  const bubble = document.createElement("div");
  bubble.className = "agent-speech-bubble pixel-speech-bubble";
  bubble.style.left = `${posX}px`;
  bubble.style.top = `${posY}px`;
  bubble.innerHTML = `<strong>${agent.name}:</strong> "${text}"`;

  // Add subtle animation class
  bubble.style.animation = "floatUp 0.5s ease-out";

  overlay.appendChild(bubble);

  // Clean up after duration
  setTimeout(() => {
    if (bubble.parentNode) bubble.parentNode.removeChild(bubble);
  }, 4500);
}

// Get contextual speech based on agent, time, and situation
function getContextualSpeech(agent, context) {
  // Time-based speech
  const timeContext = getTimeOfDayContext();
  if (Math.random() < 0.3 && SITUATIONAL_SPEECH[timeContext]) {
    const timeSpeech =
      SITUATIONAL_SPEECH[timeContext][
        Math.floor(Math.random() * SITUATIONAL_SPEECH[timeContext].length)
      ];
    if (Math.random() < 0.5) return timeSpeech;
  }

  // Context-based speech
  if (context && SITUATIONAL_SPEECH[context]) {
    return SITUATIONAL_SPEECH[context][
      Math.floor(Math.random() * SITUATIONAL_SPEECH[context].length)
    ];
  }

  // Fallback to agent's speech pool
  return getRandomSpeechFromPool(agent, agent.currentState);
}

// Enhanced updateAgentSpeech with more sophisticated patterns
function updateAgentSpeech(agent) {
  // Update speech periodically based on state and context
  if (Math.random() < 0.015) {
    // Slightly reduced frequency for more natural feel
    // Occasionally use time/contextual speech
    if (Math.random() < 0.4) {
      agent.speech = getContextualSpeech(agent, null);
    } else {
      // Use state-specific speech
      agent.speech = getRandomSpeechFromPool(agent, agent.currentState);
    }

    // Track topic to avoid immediate repetition
    trackRecentTopic(agent.speech);
  }
}

// Track recent topics to reduce repetition
function trackRecentTopic(topic) {
  DIALOGUE_STATE.recentTopics.push(topic);
  // Keep only recent topics
  if (DIALOGUE_STATE.recentTopics.length > 10) {
    DIALOGUE_STATE.recentTopics.shift();
  }
}

// Check if topic was recently used
function wasTopicRecentlyUsed(topic) {
  return DIALOGUE_STATE.recentTopics.includes(topic);
}

// Enhanced getRandomSpeechFromPool with repetition avoidance
function getRandomSpeechFromPool(agent, state) {
  // Filter speech pool by state-relevant topics
  const relevantSpeeches = agent.speechPool.filter(
    (speech) =>
      !wasTopicRecentlyUsed(speech) &&
      (speech.toLowerCase().includes(state) ||
        state === "typing" ||
        state === "idle" ||
        Math.random() < 0.3), // 30% chance to include any speech for variety
  );

  // If no specific matches or all used recently, use general pool with freshness check
  let pool = relevantSpeeches.length > 0 ? relevantSpeeches : agent.speechPool;

  // Filter out recently used topics from pool
  pool = pool.filter((speech) => !wasTopicRecentlyUsed(speech));

  // If everything was recently used, reset tracking and use full pool
  if (pool.length === 0) {
    DIALOGUE_STATE.recentTopics = [];
    pool = agent.speechPool;
  }

  return pool[Math.floor(Math.random() * pool.length)];
}

// Enhanced triggerTeamCollaborationWorkflow with physical movement to War Room chairs and dialogue
export function triggerTeamCollaborationWorkflow(goal) {
  playSciFiSound("chime");

  // Conference seats around the central War Room Matrix table (table center: 361, 283)
  const CONF_SEATS = {
    ALICE: { x: 361, y: 240 }, // North chair
    BOB: { x: 305, y: 283 }, // West chair
    CAROL: { x: 417, y: 283 }, // East chair
    DAVE: { x: 361, y: 326 }, // South chair
  };

  const meetingDuration = 12500; // 12.5 seconds meeting sync
  const now = Date.now();

  // Physically navigate all agents to their conference seats
  Object.keys(CONF_SEATS).forEach((agentKey) => {
    const agent = AGENTS[agentKey];
    if (!agent) return;

    agent.isSleeping = false;
    agent.currentState = "working";
    agent.status = "collaborating";

    const seat = CONF_SEATS[agentKey];
    const waypoints = getPathTo(agent.x, agent.y, seat.x, seat.y);
    const nextWp = waypoints.shift();
    if (nextWp) {
      agent.targetX = nextWp.x;
      agent.targetY = nextWp.y;
    }
    agent.waypointQueue = waypoints;
    agent.isWalking = true;
    agent.walkSpeed = 1.35; // Brisk walk to conference

    // Hold at conference chair
    agent.poiWaitTimer = now + meetingDuration;
    agent.currentEmote = "⚡";
    agent.emoteTimer = now + 3500;
  });

  // Staggered interactive war room sync sequence
  triggerTownSpeech(
    "ALICE",
    `War Room active: "${(goal || "Cluster Sync").substring(0, 32)}..."`,
    "collaborative",
  );

  setTimeout(() => {
    if (AGENTS.BOB) {
      AGENTS.BOB.currentEmote = "💻";
      AGENTS.BOB.emoteTimer = Date.now() + 3000;
    }
    playSciFiSound("keystroke");
    triggerTownSpeech(
      "BOB",
      "Linux kernel and architecture ready. All sub-processes staged.",
      "collaborative",
    );
  }, 2200);

  setTimeout(() => {
    if (AGENTS.CAROL) {
      AGENTS.CAROL.currentEmote = "☕";
      AGENTS.CAROL.emoteTimer = Date.now() + 3000;
    }
    playSciFiSound("espresso");
    triggerTownSpeech(
      "CAROL",
      "Mobile bridge synchronized. Device telemetry streaming nominal.",
      "collaborative",
    );
  }, 4600);

  setTimeout(() => {
    if (AGENTS.DAVE) {
      AGENTS.DAVE.currentEmote = "🛡️";
      AGENTS.DAVE.emoteTimer = Date.now() + 3000;
    }
    playSciFiSound("sentry_alert");
    triggerTownSpeech(
      "DAVE",
      "Perimeter locked. Zero intrusion threats detected. Cleared to execute.",
      "collaborative",
    );
  }, 7000);

  setTimeout(() => {
    if (AGENTS.ALICE) {
      AGENTS.ALICE.currentEmote = "💡";
      AGENTS.ALICE.emoteTimer = Date.now() + 3500;
    }
    playSciFiSound("warp_sprint");
    triggerTownSpeech(
      "ALICE",
      "All nodes synchronized! Commencing mission execution.",
      "collaborative",
    );
  }, 9500);

  // Conclusion: celebration and release back to workstations
  setTimeout(() => {
    Object.keys(CONF_SEATS).forEach((agentKey) => {
      const agent = AGENTS[agentKey];
      if (agent) {
        agent.status = "idle";
        agent.currentEmote = "✨";
        agent.emoteTimer = Date.now() + 3000;
      }
    });
  }, meetingDuration);
}

// Periodic ambient dialogue system
function updateAmbientDialogue() {
  // Global ambient dialogue updates
  if (Date.now() - DIALOGUE_STATE.lastGlobalUpdate > 15000) {
    // Every 15 seconds
    DIALOGUE_STATE.lastGlobalUpdate = Date.now();

    // Randomly select an agent for ambient commentary
    const agentKeys = Object.keys(AGENTS);
    const randomAgentKey =
      agentKeys[Math.floor(Math.random() * agentKeys.length)];
    const agent = AGENTS[randomAgentKey];

    // 30% chance for ambient dialogue
    if (Math.random() < 0.3) {
      const timeContext = getTimeOfDayContext();
      const ambientSpeech = getContextualSpeech(agent, timeContext);
      triggerTownSpeech(randomAgentKey, ambientSpeech, "ambient");
    }
  }
}

// Add ambient dialogue call to render loop
// This will be added to the updateAgentBehaviors function later

export function updateTownBadges(subAgents) {
  const countTag = document.getElementById("resident-count-tag");
  if (countTag && subAgents) {
    const len = Object.keys(subAgents).length || 4;
    countTag.textContent = `${len}/7 seat`;
  }
}

export function setTownCameraTarget() {
  // Compatibility wrapper
}

function drawPixelEmoteBubble(agent, x, y) {
  let emote = null;
  const now = Date.now();

  if (agent.status === "executing") {
    emote = "⚡";
  } else if (
    agent.currentEmote &&
    (!agent.emoteTimer || now < agent.emoteTimer)
  ) {
    emote = agent.currentEmote;
  } else if (agent.currentState === "sleeping" && agent.isSleeping) {
    emote = "😴";
  } else if (agent.currentState === "thinking") {
    emote = "💡";
  } else if (agent.currentState === "debugging") {
    emote = "🐛";
  } else if (agent.currentState === "collaborating") {
    emote = "💬";
  }

  if (!emote) return;

  const floatY = y + Math.sin(simTime * 4.5) * 2;
  const bubbleW = 18;
  const bubbleH = 16;
  const bubbleX = Math.round(x - bubbleW / 2);
  const bubbleY = Math.round(floatY - bubbleH);

  ctx.save();
  // Retro dark backdrop
  ctx.fillStyle = "rgba(10, 15, 30, 0.94)";
  ctx.fillRect(bubbleX, bubbleY, bubbleW, bubbleH);

  // Border color based on emote
  let borderColor = "#00f0ff";
  if (emote === "⚡") borderColor = "#f59e0b";
  else if (emote === "☕") borderColor = "#d97706";
  else if (emote === "💧") borderColor = "#38bdf8";
  else if (emote === "🐛") borderColor = "#ef4444";
  else if (emote === "✨") borderColor = "#ec4899";
  else if (emote === "😴") borderColor = "#818cf8";
  else if (emote === "💬") borderColor = "#10b981";

  ctx.strokeStyle = borderColor;
  ctx.lineWidth = 1;
  ctx.strokeRect(bubbleX, bubbleY, bubbleW, bubbleH);

  // Pixel pointer triangle
  ctx.fillStyle = borderColor;
  ctx.fillRect(x - 1, bubbleY + bubbleH, 2, 2);
  ctx.fillRect(x - 0.5, bubbleY + bubbleH + 2, 1, 1);

  // Emote text / icon
  ctx.font = "10px monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(emote, x, bubbleY + bubbleH / 2 + 1);
  ctx.restore();
}

export function openAgentMissionDrawer(agentKey) {
  const drawer = document.getElementById("agent-mission-drawer");
  const agent = AGENTS[agentKey];
  if (!drawer || !agent) return;

  activeAgentKey = agentKey;
  drawer.classList.remove("hidden");
  playSciFiSound("activate");

  const nameEl = document.getElementById("drawer-agent-name");
  const roleEl = document.getElementById("drawer-agent-role");
  const statusEl = document.getElementById("drawer-agent-status");
  const avatarEl = document.getElementById("drawer-agent-avatar");
  const taskInput = document.getElementById("drawer-task-input");
  const presetsContainer = document.getElementById("drawer-mission-presets");

  if (nameEl) nameEl.textContent = agent.name.toUpperCase();
  if (roleEl) roleEl.textContent = agent.role;
  if (statusEl) {
    statusEl.textContent = (agent.status || "IDLE").toUpperCase();
    statusEl.className = `status-badge ${agent.status === "executing" ? "badge-executing" : "badge-idle"}`;
  }
  if (avatarEl) avatarEl.style.backgroundColor = agent.shirtColor || "#38bdf8";
  if (taskInput) {
    taskInput.value = "";
    taskInput.placeholder = `Assign mission to ${agent.name}...`;
    setTimeout(() => taskInput.focus(), 80);
  }

  if (presetsContainer) {
    const presetsMap = {
      ALICE: [
        "Plan Architecture",
        "System Health Audit",
        "Coordinate Team Goals",
      ],
      BOB: ["Scan System Ports", "Audit RAM & Cache", "Check Security Issues"],
      CAROL: [
        "Research Web Docs",
        "Analyze API Specs",
        "Summarize Project Info",
      ],
      DAVE: [
        "Refactor Module",
        "Profile Execution Speed",
        "Generate Unit Tests",
      ],
    };
    const presets = presetsMap[agentKey] || [
      "Optimize System",
      "Analyze Status",
      "Inspect Logs",
    ];
    presetsContainer.innerHTML = presets
      .map(
        (p) => `
      <button class="drawer-preset-btn" data-preset="${p}">
        <i class="fas fa-bolt"></i> ${p}
      </button>
    `,
      )
      .join("");

    presetsContainer.querySelectorAll(".drawer-preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (taskInput) {
          taskInput.value = btn.getAttribute("data-preset");
          taskInput.focus();
        }
      });
    });
  }
}

export function closeAgentMissionDrawer() {
  const drawer = document.getElementById("agent-mission-drawer");
  if (drawer) drawer.classList.add("hidden");
}

if (typeof window !== "undefined") {
  window.openAgentMissionDrawer = openAgentMissionDrawer;
  window.closeAgentMissionDrawer = closeAgentMissionDrawer;
  window.triggerAgentTaskSprint = triggerAgentTaskSprint;
  window.triggerAgentVictory = triggerAgentVictory;
}
