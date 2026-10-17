"""
Stonic AI — RLHF Reward Learner
================================
Collects user feedback (👍 ❤️ 👎) on Stonic's responses and trains
a lightweight neural reward model to prefer better responses over time.

Architecture:
  User clicks 👍 / ❤️ / 👎 on a message
      ↓
  Feedback stored in SQLite (query, response, reward: +1 / +2 / -1)
      ↓
  RewardModel (2-layer FFNN) trained on these pairs
      ↓
  reward_learner.score(query, response) → float [0, 1]
  (Used to re-rank candidate responses before sending to user)
      ↓
  Higher reward = more likely to be selected as final response

Usage:
    from services.reward_learner import reward_learner

    # Store feedback
    reward_learner.record_feedback(query, response, feedback="like")

    # Score a candidate response
    score = reward_learner.score(query, candidate_response)

    # Trigger retraining (call nightly or after 50+ new feedbacks)
    reward_learner.train()
"""

import sqlite3
import time
import math
import pickle
import random
from pathlib import Path
from typing import List, Dict

PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH    = PROJECT_ROOT / "data" / "jarvis_memory.db"
MODEL_PATH = PROJECT_ROOT / "data" / "reward_model.pkl"


# ── Simple word-vector (same as episodic_memory, no GPU needed) ───────────────
def _word_vector(text: str, dim: int = 128) -> List[float]:
    words = (text or "").lower().split()
    vec = [0.0] * dim
    for word in words:
        idx = hash(word) % dim
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _pair_vector(query: str, response: str) -> List[float]:
    """Concatenate query + response vectors as input to reward model."""
    q_vec = _word_vector(query, 64)
    r_vec = _word_vector(response, 64)
    return q_vec + r_vec  # 128-dim


# ── Feedback reward values ────────────────────────────────────────────────────
FEEDBACK_VALUES = {
    "love":    2.0,   # ❤️  — perfect response
    "like":    1.0,   # 👍 — good response
    "neutral": 0.0,   # 😐 — meh
    "dislike": -1.0,  # 👎 — bad response
    "skip":    -0.5,  # user didn't engage
}


class _SimpleRewardModel:
    """
    Pure-Python 2-layer neural network for reward scoring.
    No PyTorch needed — works on any machine.
    Input: 128-dim (query + response) vector
    Output: scalar reward [0, 1]
    """
    INPUT_DIM  = 128
    HIDDEN_DIM = 64

    def __init__(self):
        # Xavier initialization
        self.W1 = [[random.gauss(0, math.sqrt(2 / self.INPUT_DIM)) for _ in range(self.HIDDEN_DIM)]
                   for _ in range(self.INPUT_DIM)]
        self.b1 = [0.0] * self.HIDDEN_DIM
        self.W2 = [random.gauss(0, math.sqrt(2 / self.HIDDEN_DIM)) for _ in range(self.HIDDEN_DIM)]
        self.b2 = 0.0

    def _relu(self, x: float) -> float:
        return max(0.0, x)

    def _sigmoid(self, x: float) -> float:
        try:
            return 1.0 / (1.0 + math.exp(-x))
        except OverflowError:
            return 0.0 if x < 0 else 1.0

    def forward(self, x: List[float]) -> float:
        # Layer 1: Linear + ReLU
        h = [self._relu(sum(x[i] * self.W1[i][j] for i in range(self.INPUT_DIM)) + self.b1[j])
             for j in range(self.HIDDEN_DIM)]
        # Layer 2: Linear + Sigmoid
        out = self._sigmoid(sum(h[j] * self.W2[j] for j in range(self.HIDDEN_DIM)) + self.b2)
        return out

    def train_step(self, x: List[float], target: float, lr: float = 0.01):
        """Single SGD step. Returns loss."""
        # Forward
        h_pre = [sum(x[i] * self.W1[i][j] for i in range(self.INPUT_DIM)) + self.b1[j]
                 for j in range(self.HIDDEN_DIM)]
        h = [self._relu(v) for v in h_pre]
        out_pre = sum(h[j] * self.W2[j] for j in range(self.HIDDEN_DIM)) + self.b2
        out = self._sigmoid(out_pre)

        # MSE Loss
        loss = (out - target) ** 2
        d_out = 2 * (out - target) * out * (1 - out)  # sigmoid derivative

        # Backprop: Layer 2
        d_W2 = [d_out * h[j] for j in range(self.HIDDEN_DIM)]
        d_b2 = d_out
        d_h  = [d_out * self.W2[j] for j in range(self.HIDDEN_DIM)]

        # Backprop: ReLU gate
        d_h_pre = [d_h[j] * (1 if h_pre[j] > 0 else 0) for j in range(self.HIDDEN_DIM)]

        # Update weights
        for j in range(self.HIDDEN_DIM):
            self.W2[j] -= lr * d_W2[j]
        self.b2 -= lr * d_b2

        for i in range(self.INPUT_DIM):
            for j in range(self.HIDDEN_DIM):
                self.W1[i][j] -= lr * x[i] * d_h_pre[j]
        for j in range(self.HIDDEN_DIM):
            self.b1[j] -= lr * d_h_pre[j]

        return loss


class RewardLearner:
    """
    Manages feedback collection and reward model training for Stonic.
    """

    def __init__(self, db_path: Path = DB_PATH, model_path: Path = MODEL_PATH):
        self.db_path    = db_path
        self.model_path = model_path
        self.model      = self._load_or_init_model()
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rlhf_feedback (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    query       TEXT    NOT NULL,
                    response    TEXT    NOT NULL,
                    feedback    TEXT    NOT NULL,
                    reward      REAL    NOT NULL,
                    timestamp   REAL    NOT NULL,
                    used_in_training INTEGER DEFAULT 0
                )
            """)
            conn.commit()

    def _load_or_init_model(self) -> _SimpleRewardModel:
        if self.model_path.exists():
            try:
                with open(self.model_path, "rb") as f:
                    return pickle.load(f)
            except Exception:
                pass
        return _SimpleRewardModel()

    def _save_model(self):
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.model_path, "wb") as f:
            pickle.dump(self.model, f)

    # ─────────────────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────────────────

    def record_feedback(self, query: str, response: str, feedback: str):
        """
        Store user feedback on a response.
        feedback: "love" | "like" | "neutral" | "dislike" | "skip"
        """
        reward = FEEDBACK_VALUES.get(feedback, 0.0)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO rlhf_feedback (query, response, feedback, reward, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (query[:400], response[:400], feedback, reward, time.time()))
            conn.commit()

        # Auto-retrain after every 30 new feedbacks
        count = self._count_untrained()
        if count >= 30:
            self.train()

    def score(self, query: str, response: str) -> float:
        """
        Score a (query, response) pair using the reward model.
        Returns float in [0, 1]. Higher = better response for this user.
        """
        vec = _pair_vector(query, response)
        return self.model.forward(vec)

    def train(self, epochs: int = 5, lr: float = 0.01) -> Dict:
        """
        Train reward model on all collected feedback.
        Safe to call anytime — uses all feedback data.
        """
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("""
                SELECT query, response, reward FROM rlhf_feedback
                ORDER BY timestamp DESC LIMIT 500
            """).fetchall()

        if not rows:
            return {"trained": False, "reason": "no feedback data yet"}

        total_loss = 0.0
        for _ in range(epochs):
            random.shuffle(rows)  # Shuffle for better generalization
            epoch_loss = 0.0
            for query, response, reward in rows:
                # Normalize reward to [0, 1]
                target = (reward + 2.0) / 4.0  # maps [-2, 2] → [0, 1]
                vec = _pair_vector(query, response)
                loss = self.model.train_step(vec, target, lr=lr)
                epoch_loss += loss
            total_loss += epoch_loss

        # Mark all feedback as used
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE rlhf_feedback SET used_in_training = 1")
            conn.commit()

        self._save_model()
        avg_loss = total_loss / (epochs * max(1, len(rows)))
        return {
            "trained": True,
            "samples": len(rows),
            "epochs": epochs,
            "avg_loss": round(avg_loss, 6),
        }

    def feedback_stats(self) -> Dict:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("""
                SELECT feedback, COUNT(*) FROM rlhf_feedback GROUP BY feedback
            """).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM rlhf_feedback").fetchone()[0]
        return {
            "total_feedbacks": total,
            "breakdown": {r[0]: r[1] for r in rows},
            "untrained_pending": self._count_untrained(),
        }

    def _count_untrained(self) -> int:
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM rlhf_feedback WHERE used_in_training = 0"
            ).fetchone()[0]

    # ── Phase 5: behavior guidance distilled from real feedback ──────────
    # The decision engine includes this in its context so the AI's choices are
    # shaped by what the human actually liked/disliked — learning, not rules.
    def recent_summary(self, limit: int = 5) -> str:
        """Short text: what recent feedback says about the AI's behavior."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                rows = conn.execute(
                    """SELECT query, response, feedback FROM rlhf_feedback
                       ORDER BY timestamp DESC LIMIT ?""",
                    (limit * 3,),
                ).fetchall()
        except Exception:
            return ""
        if not rows:
            return ""
        likes = sum(1 for r in rows if r[2] in ("like", "love"))
        dislikes = sum(1 for r in rows if r[2] == "dislike")
        bits = [f"{likes} liked, {dislikes} disliked in recent feedback"]
        bad = [r for r in rows if r[2] == "dislike"][:3]
        for q, resp, _ in bad:
            bits.append(f"avoid repeating: '{q[:70]}' → '{resp[:70]}'")
        good = [r for r in rows if r[2] in ("like", "love")][:2]
        for q, resp, _ in good:
            bits.append(f"worked well: '{q[:70]}' → '{resp[:70]}'")
        return "; ".join(bits)[:600]


# ── Singleton ─────────────────────────────────────────────────────────────────
reward_learner = RewardLearner()
