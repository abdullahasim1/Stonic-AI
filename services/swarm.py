"""Swarm Intelligence — N parallel sub-agents, merged answer."""
import asyncio
import os
import time
import uuid
from typing import Dict, List

from services.llm_gateway import llm_gateway

# ponytail: env knob up to 100 agents; merge prompt only uses first 10 partials
MAX_AGENTS = max(1, min(int(os.environ.get("SWARM_MAX_AGENTS", "5")), 100))

ANGLES = [
    "Think step-by-step as a meticulous planner.",
    "Think as a creative contrarian who challenges assumptions.",
    "Think as an engineer focused on practical execution.",
    "Think as a researcher who cites reasoning clearly.",
    "Think as a skeptic who lists risks and edge cases.",
]


class Swarm:
    def __init__(self):
        self.history: List[Dict] = []

    async def run(self, task: str, agents: int = 3) -> Dict:
        agents = max(1, min(int(agents), MAX_AGENTS))
        angles = [ANGLES[i % len(ANGLES)] + (f" Perspective #{i + 1}." if i >= len(ANGLES) else "") for i in range(agents)]

        async def worker(angle: str) -> str:
            prompt = f"{angle}\nTask: {task}\nGive a concise useful response."
            try:
                # Cap each agent so one dead provider can't hang the whole swarm run.
                return (await asyncio.wait_for(llm_gateway.generate(prompt, temperature=0.7), timeout=20.0)) or ""
            except Exception:
                return ""

        started = time.time()
        parts = await asyncio.gather(*[worker(a) for a in angles])
        parts = [p for p in parts if p]

        merged = ""
        if len(parts) > 1:
            merge_prompt = (
                "Merge these parallel agent answers into one best final answer. "
                "Keep the useful parts, drop redundancy.\n\n"
                + "\n\n---\n".join(f"Agent {i+1}:\n{p[:1500]}" for i, p in enumerate(parts[:10]))
            )
            try:
                merged = (await asyncio.wait_for(llm_gateway.generate(merge_prompt, temperature=0.4), timeout=20.0)) or parts[0]
            except Exception:
                merged = parts[0]
        elif parts:
            merged = parts[0]

        result = {
            "run_id": uuid.uuid4().hex[:10],
            "task": task,
            "agents": agents,
            "partials": parts,
            "answer": merged,
            "duration_s": round(time.time() - started, 2),
        }
        self.history.append(result)
        self.history = self.history[-20:]
        return result


swarm = Swarm()
