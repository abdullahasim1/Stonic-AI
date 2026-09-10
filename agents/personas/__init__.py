"""
Persona Architecture — 3-Layer Human Brain Model
=================================================
LAYER 1 — SOUL:    Who she IS (fixed identity, ~20 lines)
LAYER 2 — RELATION: How she speaks (voice + few-shot examples)
LAYER 3 — MOMENT:  Right-now context (time/energy/activity — dynamic)

Each persona file exports a `build_layers()` returning the three layers.
The agent assembles: soul + relation + moment + memory + tools.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class PersonaLayers:
    """The 3 assembled layers of a persona."""
    soul: str                    # identity — never changes
    relation: str                 # voice rules + few-shot examples
    moment_rules: str = ""       # how to adapt to time/energy (optional)
    json_mode: bool = True        # whether this persona returns JSON schema
    display: Dict = field(default_factory=dict)  # UI metadata (name, icon, color)


# Lazy registry — personas import on demand
_PERSONA_FILES = {
    "STONIC": "stonic",
    "ALICE": "alice",
    "BOB": "bob",
    "CAROL": "carol",
    "DAVE": "dave",
}


def get_persona_layers(agent_key: str, evolution: dict = None) -> PersonaLayers:
    """Load and return the 3 layers for an agent persona.

    Args:
        agent_key: STONIC/ALICE/BOB/CAROL/DAVE
        evolution: optional soul_engine.get_evolution_stage() dict — Stonic's
                   Relation layer unlocks deeper voice traits as the
                   relationship grows (personality evolution).
    """
    key = (agent_key or "STONIC").upper()
    module_name = _PERSONA_FILES.get(key, "stonic")
    try:
        import importlib
        mod = importlib.import_module(f"agents.personas.{module_name}")
        # Stonic accepts evolution; functional agents ignore it
        try:
            return mod.build_layers(evolution=evolution)
        except TypeError:
            return mod.build_layers()
    except Exception as e:
        print(f"[Personas] {key} failed to load ({e}) — falling back to Stonic")
        import agents.personas.stonic as fallback
        try:
            return fallback.build_layers(evolution=evolution)
        except TypeError:
            return fallback.build_layers()


def list_personas() -> List[str]:
    return list(_PERSONA_FILES.keys())
