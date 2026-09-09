// =========================================================
// AGENT TOWN ENGINE - Pathfinding, Walking, Animation Logic
// =========================================================

import { AGENTS, POI_TRIGGER_POINTS, AGENT_DIALOGUES } from "./agent_town_data.js";

export function getPathTo(startX, startY, endX, endY) {
  const waypoints = [];
  const isUpperStart = startY < 125;
  const isUpperEnd = endY < 125;

  if (isUpperStart && !isUpperEnd) {
    waypoints.push({ x: 340, y: 135 });
    if (endX < 260 && endY > 200) waypoints.push({ x: 260, y: 200 });
    else if (endX > 400 && endY > 200) waypoints.push({ x: 380, y: 200 });
  } else if (!isUpperStart && isUpperEnd) {
    if (startX < 260 && startY > 200) waypoints.push({ x: 260, y: 200 });
    else if (startX > 400 && startY > 200) waypoints.push({ x: 380, y: 200 });
    waypoints.push({ x: 340, y: 135 });
  } else if (startX < 280 && endX > 400 && startY > 150) {
    waypoints.push({ x: 340, y: 220 });
  } else if (startX > 400 && endX < 280 && startY > 150) {
    waypoints.push({ x: 340, y: 220 });
  }

  waypoints.push({ x: endX, y: endY });
  return waypoints;
}

export function updateAgentWalking(agent) {
  const now = Date.now();

  if (agent.status === "executing") {
    const distToHome = Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY);
    if (distToHome > 5) {
      if (!agent.isWalking || agent.targetX !== agent.homeX || agent.targetY !== agent.homeY) {
        agent.waypointQueue = getPathTo(agent.x, agent.y, agent.homeX, agent.homeY);
        const nextWp = agent.waypointQueue.shift();
        if (nextWp) { agent.targetX = nextWp.x; agent.targetY = nextWp.y; }
        agent.isWalking = true;
        agent.walkSpeed = 2.8;
        agent.currentEmote = "⚡";
        agent.emoteTimer = now + 8000;
        agent.poiWaitTimer = 0;
      }
    } else {
      agent.x = agent.homeX;
      agent.y = agent.homeY;
      agent.isWalking = false;
      agent.currentState = "typing";
    }
  }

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

      if (agent.waypointQueue && agent.waypointQueue.length > 0) {
        const nextWp = agent.waypointQueue.shift();
        agent.targetX = nextWp.x;
        agent.targetY = nextWp.y;
      } else {
        agent.isWalking = false;
        agent.walkCycle = 0;
        const isHome = Math.hypot(agent.x - agent.homeX, agent.y - agent.homeY) < 5;
        if (isHome) {
          agent.x = agent.homeX;
          agent.y = agent.homeY;
          agent.wanderCooldown = now + 18000 + Math.random() * 25000;
          if (agent.name === "Carol" && agent.status !== "executing") {
            agent.currentState = "sleeping";
            agent.isSleeping = true;
          }
        } else {
          agent.poiWaitTimer = now + (agent.currentPoiDuration || 7000);
          if (agent.currentPoiEmote) agent.currentEmote = agent.currentPoiEmote;
          agent.emoteTimer = now + (agent.currentPoiDuration || 7000);
        }
      }
    } else {
      agent.x += (dx / dist) * speed;
      agent.y += (dy / dist) * speed;
    }
  }
}

export function triggerRandomWander(agent) {
  const now = Date.now();
  if (now < agent.wanderCooldown || agent.isWalking || agent.status === "executing") return;

  const targetPoi = POI_TRIGGER_POINTS[Math.floor(Math.random() * POI_TRIGGER_POINTS.length)];
  agent.currentPoiEmote = targetPoi.emote;
  agent.currentPoiDuration = targetPoi.duration;
  agent.waypointQueue = getPathTo(agent.x, agent.y, targetPoi.x, targetPoi.y);
  const nextWp = agent.waypointQueue.shift();
  if (nextWp) {
    agent.targetX = nextWp.x;
    agent.targetY = nextWp.y;
    agent.isWalking = true;
    agent.walkSpeed = 0.8 + Math.random() * 0.4;
  }
}

export function triggerCollaboration(agentA, agentB) {
  const key = [agentA.key, agentB.key].sort().join("-");
  const dialogues = AGENT_DIALOGUES[key];
  if (!dialogues || dialogues.length === 0) return;

  const dialogue = dialogues[Math.floor(Math.random() * dialogues.length)];
  const midX = (agentA.x + agentB.x) / 2;
  const midY = (agentA.y + agentB.y) / 2;

  agentA.waypointQueue = getPathTo(agentA.x, agentA.y, midX - 20, midY);
  const nextWpA = agentA.waypointQueue.shift();
  if (nextWpA) { agentA.targetX = nextWpA.x; agentA.targetY = nextWpA.y; agentA.isWalking = true; }

  agentB.waypointQueue = getPathTo(agentB.x, agentB.y, midX + 20, midY);
  const nextWpB = agentB.waypointQueue.shift();
  if (nextWpB) { agentB.targetX = nextWpB.x; agentB.targetY = nextWpB.y; agentB.isWalking = true; }

  setTimeout(() => {
    agentA.currentEmote = "💬";
    agentA.emoteTimer = Date.now() + 6000;
    agentB.currentEmote = "💬";
    agentB.emoteTimer = Date.now() + 6000;
  }, 3000);
}

export function updateAllAgents() {
  Object.values(AGENTS).forEach(agent => {
    updateAgentWalking(agent);
    triggerRandomWander(agent);
  });

  if (Math.random() < 0.0008) {
    const agentKeys = Object.keys(AGENTS);
    const keyA = agentKeys[Math.floor(Math.random() * agentKeys.length)];
    let keyB = agentKeys[Math.floor(Math.random() * agentKeys.length)];
    while (keyB === keyA) keyB = agentKeys[Math.floor(Math.random() * agentKeys.length)];
    triggerCollaboration(AGENTS[keyA], AGENTS[keyB]);
  }
}
