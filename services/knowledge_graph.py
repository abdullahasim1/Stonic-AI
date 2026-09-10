"""
Knowledge Graph Service — Entity-relationship tracking with LLM-powered extraction
"""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field, asdict
from collections import defaultdict

from services.config import config

ENTITY_TYPES = ["person", "project", "concept", "tool", "location", "event", "organization"]


@dataclass
class Entity:
    id: str
    name: str
    entity_type: str
    properties: dict[str, Any] = field(default_factory=dict)
    connections: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Edge:
    id: str
    from_entity: str
    to_entity: str
    relationship: str
    weight: float = 1.0
    context: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class KnowledgeGraph:
    """Entity-relationship graph with LLM-powered extraction from conversation."""

    def __init__(self) -> None:
        self._data_path: Path = Path(__file__).parent.parent / "data" / "knowledge_graph.json"
        self._entities: dict[str, dict[str, Any]] = {}
        self._edges: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        try:
            if self._data_path.exists():
                with open(self._data_path) as f:
                    data = json.load(f)
                    self._entities = data.get("entities", {})
                    self._edges = data.get("edges", {})
        except Exception:
            self._entities = {}
            self._edges = {}

    def _save(self) -> None:
        try:
            self._data_path.parent.mkdir(exist_ok=True)
            with open(self._data_path, "w") as f:
                json.dump({
                    "entities": self._entities,
                    "edges": self._edges,
                }, f, indent=2)
        except Exception:
            pass

    def _gen_id(self) -> str:
        return uuid.uuid4().hex[:8]

    def add_entity(self, name: str, entity_type: str, properties: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        """Add a node to the knowledge graph."""
        entity_id = self._gen_id()
        entity = {
            "id": entity_id,
            "name": name,
            "entity_type": entity_type if entity_type in ENTITY_TYPES else "concept",
            "properties": properties or {},
            "connections": [],
            "created_at": datetime.now().isoformat(),
        }
        self._entities[entity_id] = entity
        self._save()
        return entity

    def add_edge(self, from_id: str, to_id: str, relationship: str, context: str = "") -> dict[str, Any]:
        """Add a connection between two entities."""
        if from_id not in self._entities or to_id not in self._entities:
            return {"error": "One or both entities not found"}
        edge_id = self._gen_id()
        edge = {
            "id": edge_id,
            "from_entity": from_id,
            "to_entity": to_id,
            "relationship": relationship,
            "weight": 1.0,
            "context": context,
            "created_at": datetime.now().isoformat(),
        }
        self._edges[edge_id] = edge
        self._entities[from_id]["connections"].append(edge_id)
        self._entities[to_id]["connections"].append(edge_id)
        self._save()
        return edge

    def get_entity(self, entity_id: str) -> Optional[dict[str, Any]]:
        """Get entity details with its connections."""
        entity = self._entities.get(entity_id)
        if not entity:
            return None
        connected = []
        for edge_id in entity.get("connections", []):
            edge = self._edges.get(edge_id)
            if edge:
                other_id = edge["to_entity"] if edge["from_entity"] == entity_id else edge["from_entity"]
                other = self._entities.get(other_id, {})
                connected.append({
                    "edge": edge,
                    "other_entity": other.get("name", "unknown"),
                })
        return {**entity, "connected_to": connected}

    def search_entities(self, query: str, entity_type: Optional[str] = None) -> list[dict[str, Any]]:
        """Search entities by name or type."""
        q = query.lower()
        results = []
        for e in self._entities.values():
            if entity_type and e["entity_type"] != entity_type:
                continue
            if q in e["name"].lower() or q in json.dumps(e.get("properties", {})).lower():
                results.append(e)
        return results

    def get_entity_type(self, entity_type: str) -> list[dict[str, Any]]:
        """Get all entities of a given type."""
        return [e for e in self._entities.values() if e["entity_type"] == entity_type]

    def get_relationships(self, entity_id: str) -> list[dict[str, Any]]:
        """Get all connections for an entity."""
        entity = self._entities.get(entity_id)
        if not entity:
            return []
        relationships = []
        for edge_id in entity.get("connections", []):
            edge = self._edges.get(edge_id)
            if edge:
                other_id = edge["to_entity"] if edge["from_entity"] == entity_id else edge["from_entity"]
                other = self._entities.get(other_id, {})
                relationships.append({
                    "edge": edge,
                    "other": {"id": other_id, "name": other.get("name", "?"), "type": other.get("entity_type", "?")},
                    "direction": "outgoing" if edge["from_entity"] == entity_id else "incoming",
                })
        return relationships

    async def extract_from_conversation(self, text: str) -> dict[str, Any]:
        """Use LLM to extract entities and relationships from text."""
        prompt = (
            "Extract entities and relationships from this text. "
            "Return ONLY JSON: {\"entities\": [{\"name\": \"...\", \"type\": \"person|project|concept|tool|location\", "
            "\"properties\": {}}], \"relationships\": [{\"from\": \"...\", \"to\": \"...\", "
            "\"relationship\": \"...\", \"context\": \"\"}]}. "
            f"Text: \"{text[:1000]}\""
        )
        try:
            import httpx
            async with httpx.AsyncClient(timeout=20.0) as client:
                res = await client.post(
                    "http://localhost:8000/v1/chat/completions",
                    json={
                        "model": "groq",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.2,
                    },
                )
            if res.status_code == 200:
                raw = res.json()["choices"][0]["message"]["content"].strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                parsed = json.loads(raw)
                created_entities: dict[str, str] = {}  # name -> id
                new_entities = []
                new_edges = []
                for ent in parsed.get("entities", []):
                    result = self.add_entity(ent["name"], ent.get("type", "concept"), ent.get("properties", {}))
                    created_entities[ent["name"]] = result["id"]
                    new_entities.append(result)
                for rel in parsed.get("relationships", []):
                    from_id = created_entities.get(rel["from"])
                    to_id = created_entities.get(rel["to"])
                    if from_id and to_id:
                        edge = self.add_edge(from_id, to_id, rel["relationship"], rel.get("context", ""))
                        new_edges.append(edge)
                return {"entities_created": len(new_entities), "edges_created": len(new_edges)}
        except Exception:
            pass
        return {"entities_created": 0, "edges_created": 0, "error": "LLM extraction failed"}

    def get_context(self, entity_id: str, depth: int = 2) -> dict[str, Any]:
        """Get subgraph around an entity up to N hops."""
        if entity_id not in self._entities:
            return {"error": "Entity not found"}
        visited_entities: set[str] = set()
        visited_edges: set[str] = set()
        queue = [(entity_id, 0)]
        while queue:
            current, d = queue.pop(0)
            if current in visited_entities or d > depth:
                continue
            visited_entities.add(current)
            entity = self._entities.get(current, {})
            for edge_id in entity.get("connections", []):
                if edge_id in visited_edges:
                    continue
                visited_edges.add(edge_id)
                edge = self._edges.get(edge_id, {})
                neighbor = edge.get("to_entity") if edge.get("from_entity") == current else edge.get("from_entity")
                if neighbor and neighbor not in visited_entities:
                    queue.append((neighbor, d + 1))
        entities = [self._entities[eid] for eid in visited_entities if eid in self._entities]
        edges = [self._edges[eid] for eid in visited_edges if eid in self._edges]
        return {"entities": entities, "edges": edges, "center": entity_id}

    def get_stats(self) -> dict[str, Any]:
        """Graph statistics."""
        type_counts: dict[str, int] = defaultdict(int)
        for e in self._entities.values():
            type_counts[e.get("entity_type", "unknown")] += 1
        relationship_counts: dict[str, int] = defaultdict(int)
        for edge in self._edges.values():
            relationship_counts[edge.get("relationship", "unknown")] += 1
        return {
            "total_entities": len(self._entities),
            "total_edges": len(self._edges),
            "entity_types": dict(type_counts),
            "relationship_types": dict(relationship_counts),
            "avg_connections": round(
                sum(len(e.get("connections", [])) for e in self._entities.values()) / max(len(self._entities), 1), 1
            ),
        }

    def export_graph(self) -> dict[str, Any]:
        """Export the full graph as JSON."""
        return {
            "entities": list(self._entities.values()),
            "edges": list(self._edges.values()),
            "stats": self.get_stats(),
            "exported_at": datetime.now().isoformat(),
        }


knowledge_graph = KnowledgeGraph()
