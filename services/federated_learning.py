"""Federated Learning (minimal) — local pattern rounds without raw data sharing."""
import json
import os
import time
from pathlib import Path
from typing import Dict, List

import httpx

DATA = Path(__file__).parent.parent / "data" / "federated.json"


class FederatedLearning:
    """
    Single-device federated-style learning: train locally on corrections,
    exchange only weight deltas / aggregate stats with peers (never raw chat).
    ponytail: averages reward-model weights across peers; full FedAvg w/ secure
    aggregation if multi-user throughput matters.
    """

    def __init__(self):
        self.rounds = 0
        self._load()

    def _load(self):
        try:
            if DATA.exists():
                d = json.loads(DATA.read_text())
                self.rounds = d.get("rounds", 0)
        except Exception:
            pass

    def _save(self):
        try:
            DATA.parent.mkdir(parents=True, exist_ok=True)
            DATA.write_text(json.dumps({"rounds": self.rounds, "updated_at": time.time()}, indent=2))
        except Exception:
            pass

    def _peers(self) -> List[str]:
        raw = os.environ.get("FEDERATED_PEERS", "").strip()
        return [p.strip() for p in raw.split(",") if p.strip()]

    def local_update(self) -> Dict:
        """Train on local feedback, export weight delta only."""
        weights = []
        trained = False
        try:
            from services.reward_learner import reward_learner
            res = reward_learner.train(epochs=5)
            trained = bool(res.get("trained"))
            model = getattr(reward_learner, "_model", None)
            if model is not None:
                for attr in ("w", "weights", "W"):
                    if hasattr(model, attr):
                        w = getattr(model, attr)
                        weights = list(w) if not isinstance(w, list) else w
                        break
        except Exception:
            pass
        from services.learning_engine import learning_engine
        try:
            summary = learning_engine.get_learning_summary()
        except Exception:
            summary = {}
        return {
            "weights": [float(w) for w in weights],
            "trained": trained,
            "stats": {
                "mistakes": len(summary.get("mistakes", [])) if isinstance(summary, dict) else 0,
            },
            "ts": time.time(),
        }

    @staticmethod
    def average_weights(list_of_weights: List[List[float]]) -> List[float]:
        if not list_of_weights:
            return []
        dim = max(len(w) for w in list_of_weights)
        acc = [0.0] * dim
        n = 0
        for w in list_of_weights:
            if not w:
                continue
            n += 1
            for i, v in enumerate(w):
                acc[i] += float(v)
        if n == 0:
            return []
        return [x / n for x in acc]

    async def run_round(self) -> Dict:
        local = self.local_update()
        peers = self._peers()
        peer_updates = []
        errors = []
        async with httpx.AsyncClient(timeout=10) as client:
            for peer in peers:
                try:
                    res = await client.post(peer.rstrip("/") + "/api/federated/update", json={"update": local})
                    if res.status_code == 200:
                        data = res.json()
                        if data.get("update"):
                            peer_updates.append(data["update"])
                except Exception as e:
                    errors.append(f"{peer}: {e}")
        all_updates = [local] + peer_updates
        avg = self.average_weights([u.get("weights") or [] for u in all_updates])
        # Apply averaged weights back if model exposes them
        try:
            from services.reward_learner import reward_learner
            model = getattr(reward_learner, "_model", None)
            if model is not None and avg:
                for attr in ("w", "weights", "W"):
                    if hasattr(model, attr) and len(getattr(model, attr)) == len(avg):
                        setattr(model, attr, avg)
                        reward_learner._save_model()
                        break
        except Exception:
            pass
        self.rounds += 1
        self._save()
        return {
            "success": True,
            "round": self.rounds,
            "peers_contacted": len(peers),
            "updates_merged": len(all_updates),
            "errors": errors,
            "weights_dim": len(avg),
        }

    def status(self) -> Dict:
        return {
            "rounds": self.rounds,
            "peers": self._peers(),
            "note": "Raw data never leaves device — only weight deltas.",
        }


federated_learning = FederatedLearning()
