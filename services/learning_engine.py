"""
Learning Engine — Unified Self-Learning Pipeline
=================================================
Wires together: mistake learning, feedback loop, contextual memory,
auto skill creation, and proactive suggestions.
"""

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Literal
from datetime import datetime


class LearningEngine:
    """Unified learning engine that connects all learning subsystems."""

    def __init__(self) -> None:
        self._data_dir: Path = Path(__file__).parent.parent / "data"
        self._mistakes_path: Path = self._data_dir / "learned_mistakes.json"
        self._feedback_path: Path = self._data_dir / "user_feedback.json"
        self._suggestions_path: Path = self._data_dir / "proactive_suggestions.json"
        self._lessons_path: Path = self._data_dir / "lessons.json"
        self._mistakes: List[Dict[str, Any]] = []
        self._feedback: List[Dict[str, Any]] = []
        self._suggestions: List[Dict[str, Any]] = []
        self._lessons: List[Dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        """Load data from JSON files."""
        for path, target in [
            (self._mistakes_path, "_mistakes"),
            (self._feedback_path, "_feedback"),
            (self._suggestions_path, "_suggestions"),
            (self._lessons_path, "_lessons"),
        ]:
            try:
                if path.exists():
                    setattr(self, target, json.loads(path.read_text()))
            except Exception:
                pass

    def _save(self, which: str) -> None:
        """Save data to JSON file atomically."""
        path: Path = getattr(self, f"_{which}_path")
        data: List[Dict[str, Any]] = getattr(self, f"_{which}")
        try:
            path.parent.mkdir(exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data[-500:], indent=2, ensure_ascii=False))
            tmp.replace(path)
        except Exception as e:
            print(f"[LearningEngine] save {which} error: {e}")

    # ═══════════════════════════════════════════════════════════════════════
    # FIX 1: Active Learning from Mistakes
    # ═══════════════════════════════════════════════════════════════════════

    def learn_from_mistake(
        self,
        command: str,
        error: str,
        tool: str = "",
        context: str = "",
    ) -> Dict[str, Any]:
        """Record a mistake and extract lesson learned.
        
        Args:
            command: The command that was executed
            error: The error message received
            tool: The tool name that failed
            context: Additional context about the failure
            
        Returns:
            Dictionary containing mistake details and extracted lesson
        """
        mistake: Dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "command": command[:500],
            "error": error[:500],
            "tool": tool,
            "context": context[:500],
            "timestamp": datetime.now().isoformat(),
            "lesson": self._extract_lesson(command, error),
            "times_seen": 1,
            "resolved": False,
        }
        self._mistakes.append(mistake)
        self._save("mistakes")
        return mistake

    def _extract_lesson(self, command: str, error: str) -> str:
        """Auto-extract lesson from mistake.
        
        Args:
            command: The command that failed
            error: The error message
            
        Returns:
            A string describing the lesson learned
        """
        error_lower: str = error.lower()
        if "permission denied" in error_lower:
            return "Needs sudo or file permissions fix"
        if "not found" in error_lower or "no such file" in error_lower:
            return "File/path does not exist — check spelling or create first"
        if "connection refused" in error_lower or "timeout" in error_lower:
            return "Service is down or network issue — check connectivity"
        if "json" in error_lower and "decode" in error_lower:
            return "Invalid JSON response — data may be corrupted"
        if "module" in error_lower and "not found" in error_lower:
            return "Missing Python dependency — needs pip install"
        if "api" in error_lower and ("key" in error_lower or "401" in error_lower or "403" in error_lower):
            return "API key missing or invalid — check .env configuration"
        if "rate" in error_lower and "limit" in error_lower:
            return "Rate limited — wait before retrying"
        return f"Error occurred: {error[:100]}"

    def get_relevant_mistakes(self, command: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Find past mistakes relevant to current command.
        
        Args:
            command: The current command to find relevant mistakes for
            limit: Maximum number of mistakes to return
            
        Returns:
            List of relevant mistake dictionaries
        """
        cmd_lower: str = command.lower()
        relevant: List[Dict[str, Any]] = []
        for m in self._mistakes:
            if m.get("resolved"):
                continue
            # Match by tool name, keywords in command, or error type
            if (m.get("tool") and m["tool"] in cmd_lower) or \
               any(w in cmd_lower for w in m.get("command", "").lower().split()[:5]):
                relevant.append(m)
        return sorted(relevant, key=lambda x: x.get("times_seen", 1), reverse=True)[:limit]

    def mark_mistake_resolved(self, mistake_id: str) -> None:
        """Mark a mistake as resolved.
        
        Args:
            mistake_id: The ID of the mistake to mark as resolved
        """
        for m in self._mistakes:
            if m["id"] == mistake_id:
                m["resolved"] = True
                m["resolved_at"] = datetime.now().isoformat()
                break
        self._save("mistakes")

    # ═══════════════════════════════════════════════════════════════════════
    # FIX 2: Feedback Loop
    # ═══════════════════════════════════════════════════════════════════════

    def record_feedback(
        self,
        command: str,
        response: str,
        rating: Literal["good", "bad", "correction"],
        user_comment: str = "",
    ) -> Dict[str, Any]:
        """Record user feedback on agent responses.
        
        Args:
            command: The user's original command
            response: The agent's response
            rating: Feedback rating (good/bad/correction)
            user_comment: Optional comment from user
            
        Returns:
            Dictionary containing feedback details
        """
        feedback: Dict[str, Any] = {
            "id": uuid.uuid4().hex[:8],
            "command": command[:500],
            "response": response[:500],
            "rating": rating,
            "user_comment": user_comment[:500],
            "timestamp": datetime.now().isoformat(),
            "applied": False,
        }
        self._feedback.append(feedback)
        self._save("feedback")
        # Phase 5: train the reward model from real feedback, so future
        # decisions are shaped by what the human liked — learning, not rules.
        try:
            from services.reward_learner import reward_learner
            mapped = {"good": "like", "bad": "dislike", "correction": "dislike"}.get(rating, "neutral")
            reward_learner.record_feedback(command, response, mapped)
        except Exception:
            pass
        return feedback

    def get_correction_patterns(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent negative feedback to learn from.
        
        Args:
            limit: Maximum number of corrections to return
            
        Returns:
            List of feedback dictionaries with negative ratings
        """
        return [f for f in self._feedback if f["rating"] in ("bad", "correction") and not f.get("applied")][-limit:]

    def mark_feedback_applied(self, feedback_id: str) -> None:
        """Mark feedback as applied.
        
        Args:
            feedback_id: The ID of the feedback to mark as applied
        """
        for f in self._feedback:
            if f["id"] == feedback_id:
                f["applied"] = True
                break
        self._save("feedback")

    def detect_feedback_intent(self, text: str) -> Optional[Literal["good", "bad"]]:
        """Detect if user message is feedback.
        
        Args:
            text: User message to analyze
            
        Returns:
            "good" for positive, "bad" for negative, None if neutral
        """
        lower: str = text.lower().strip()
        negative: List[str] = ["galat", "wrong", "incorrect", "nahi", "ye theek nahi", "aise nahi", "dobara", "change", "fix"]
        positive: List[str] = ["sahi", "correct", "acha", "good", "nice", "perfect", "shukriya", "thanks", "bilkul"]
        if any(w in lower for w in negative):
            return "bad"
        if any(w in lower for w in positive):
            return "good"
        return None

    # ═══════════════════════════════════════════════════════════════════════
    # FIX 3: Contextual Learning (Episodic Memory Auto-Populate)
    # ═══════════════════════════════════════════════════════════════════════

    def extract_context_from_conversation(
        self,
        user_msg: str,
        agent_msg: str,
    ) -> List[Dict[str, Any]]:
        """Extract contextual facts from conversation for episodic memory.
        
        Args:
            user_msg: User's message
            agent_msg: Agent's response
            
        Returns:
            List of contextual fact dictionaries
        """
        facts: List[Dict[str, Any]] = []
        now: datetime = datetime.now()

        # Time-based context
        hour: int = now.hour
        if 0 <= hour < 6:
            time_ctx: str = "late_night"
        elif 6 <= hour < 12:
            time_ctx = "morning"
        elif 12 <= hour < 17:
            time_ctx = "afternoon"
        elif 17 <= hour < 21:
            time_ctx = "evening"
        else:
            time_ctx = "night"

        # Detect activity from user message
        activities: List[str] = []
        lower: str = user_msg.lower()
        if any(w in lower for w in ["code", "coding", "debug", "bug", "develop"]):
            activities.append("coding")
        if any(w in lower for w in ["deploy", "vercel", "build", "ship"]):
            activities.append("deployment")
        if any(w in lower for w in ["test", "testing", "pytest", "check"]):
            activities.append("testing")
        if any(w in lower for w in ["read", "docs", "documentation"]):
            activities.append("research")
        if any(w in lower for w in ["whatsapp", "message", "bhej"]):
            activities.append("communication")
        if any(w in lower for w in ["phone", "mobile", "adb"]):
            activities.append("phone_control")

        if activities:
            facts.append({
                "type": "activity_context",
                "activities": activities,
                "time_context": time_ctx,
                "timestamp": now.isoformat(),
            })

        # Detect emotional state
        if any(w in lower for w in ["tired", "thak", "exhausted", "stress"]):
            facts.append({"type": "emotional_state", "state": "tired", "timestamp": now.isoformat()})
        if any(w in lower for w in ["happy", "khush", "great", "awesome"]):
            facts.append({"type": "emotional_state", "state": "happy", "timestamp": now.isoformat()})

        return facts

    def get_time_pattern(self) -> Dict[int, int]:
        """Get user's typical activity patterns by time.
        
        Returns:
            Dictionary mapping hour to activity count
        """
        from collections import Counter
        activities_by_hour: Counter = Counter()
        for f in self._feedback + self._mistakes:
            try:
                ts: str = f.get("timestamp", "")
                if ts:
                    dt: datetime = datetime.fromisoformat(ts)
                    activities_by_hour[dt.hour] += 1
            except Exception:
                pass
        return dict(activities_by_hour)

    # ═══════════════════════════════════════════════════════════════════════
    # FIX 4: Auto Skill Learning from Tool Executions
    # ═══════════════════════════════════════════════════════════════════════

    def learn_from_tool_execution(
        self,
        tool_name: str,
        params: Dict[str, Any],
        success: bool,
        output: str,
        duration_ms: float = 0,
    ) -> Optional[Dict[str, Any]]:
        """Auto-create or update skill based on tool execution result.
        
        Args:
            tool_name: Name of the tool executed
            params: Parameters passed to the tool
            success: Whether execution was successful
            output: Tool output or error message
            duration_ms: Execution time in milliseconds
            
        Returns:
            Dictionary with error info if failed, None if successful
        """
        from agents.skill_registry import skill_registry

        if success:
            # Successful execution — update skill stats
            skill_registry.record_usage(tool_name, success=True, response_time_ms=duration_ms)
            return None
        else:
            # Failed execution — learn from mistake
            error_summary: str = output[:200] if output else "Unknown error"
            self.learn_from_mistake(
                command=f"Tool: {tool_name} with {json.dumps(params)[:200]}",
                error=error_summary,
                tool=tool_name,
            )
            return {
                "tool": tool_name,
                "error": error_summary,
                "lesson_learned": True,
            }

    def suggest_skill(self, command: str) -> Optional[Dict[str, Any]]:
        """Suggest creating a skill if command pattern repeats.
        
        Args:
            command: The command to check for repetition
            
        Returns:
            Dictionary with suggestion info, None if no suggestion
        """
        # Count similar commands in recent history
        cmd_words: set = set(command.lower().split())
        similar_count: int = 0
        for m in self._mistakes[-50:]:
            m_words: set = set(m.get("command", "").lower().split())
            if len(cmd_words & m_words) >= 2:
                similar_count += 1
        if similar_count >= 3:
            return {
                "suggest": True,
                "reason": f"Command pattern repeated {similar_count} times",
                "command": command[:200],
            }
        return None

    # ═══════════════════════════════════════════════════════════════════════
    # FIX 5: Proactive Suggestions
    # ═══════════════════════════════════════════════════════════════════════

    def generate_proactive_suggestions(self) -> List[str]:
        """Generate proactive suggestions based on patterns.
        
        Returns:
            List of suggestion strings
        """
        suggestions: List[str] = []
        now: datetime = datetime.now()
        hour: int = now.hour

        # Time-based suggestions
        if 22 <= hour or hour < 5:
            suggestions.append("Late night ho raha hai. Agar tired ho toh break lelo!")
        elif 7 <= hour < 9:
            suggestions.append("Subah ka waqt hai. Daily briefing chalau?")

        # Mistake-based suggestions
        unresolved: List[Dict[str, Any]] = [m for m in self._mistakes if not m.get("resolved")]
        if unresolved:
            recent_tool: str = unresolved[-1].get("tool", "unknown")
            suggestions.append(f"Pichla error '{recent_tool}' mein tha. Fix karna hai?")

        # Feedback-based suggestions
        negative: List[Dict[str, Any]] = [f for f in self._feedback if f["rating"] == "bad"]
        if negative:
            suggestions.append(f"Aapne {len(negative)} baar feedback diya hai. Kya improve karna chahiye?")

        # Pattern-based suggestions
        from services.pattern_engine import pattern_engine
        patterns: List[Dict[str, Any]] = pattern_engine._patterns
        if patterns:
            latest: Dict[str, Any] = patterns[-1] if patterns else {}
            if latest.get("type") == "routine":
                suggestions.append(f"Routine pattern detected: {latest.get('description', 'Check patterns')}")

        return suggestions[:5]

    def get_learning_summary(self) -> Dict[str, Any]:
        """Get overall learning stats.
        
        Returns:
            Dictionary with learning statistics
        """
        return {
            "total_mistakes": len(self._mistakes),
            "resolved_mistakes": len([m for m in self._mistakes if m.get("resolved")]),
            "total_feedback": len(self._feedback),
            "negative_feedback": len([f for f in self._feedback if f["rating"] == "bad"]),
            "proactive_suggestions": self.generate_proactive_suggestions(),
            "recent_lessons": [m.get("lesson", "") for m in self._mistakes[-5:]],
        }


    # ═══════════════════════════════════════════════════════════════════════
    # Nightly reflection — the AI reviews its own day and learns from it
    # ═══════════════════════════════════════════════════════════════════════

    async def nightly_reflection(self) -> Dict[str, Any]:
        """Review the last 24h of episodes + feedback, distill durable lessons.

        Called from the chrono daemon's dream-consolidation slot. Lessons are
        episode-driven: they come from what actually happened, never from
        hardcoded rules. Learned preferences are written to the preference
        engine (as observations, modest confidence) so tomorrow's decisions
        are shaped by today's experience.
        """
        from datetime import datetime as _dt, timedelta as _td

        try:
            from agents.episodic_memory import episodic_memory
        except Exception as e:
            return {"status": "no_memory", "error": str(e)}

        episodes = episodic_memory.recall_recent(hours=24, limit=60) or []
        if not episodes:
            return {"status": "no_episodes", "lessons": 0}

        digest_lines = []
        user_texts: List[str] = []
        for e in episodes:
            ut = (e.get("user_text") or "")[:220]
            sr = (e.get("stonic_reply") or "")[:220]
            anchor = e.get("time_anchor") or ""
            digest_lines.append(f"- [{anchor}] {ut}  →  {sr}")
            if ut and not ut.startswith("[autonomous]") and not ut.startswith("[nightly reflection]"):
                user_texts.append(ut)
        digest = "\n".join(digest_lines[:60])

        cutoff = (_dt.now() - _td(hours=24)).isoformat()
        recent_feedback = [
            f for f in self._feedback
            if str(f.get("timestamp", "")) >= cutoff
        ]
        fb_lines = [
            f"- {f.get('rating')}: {f.get('command', '')[:120]}"
            + (f" (note: {f.get('user_comment', '')[:120]})" if f.get("user_comment") else "")
            for f in recent_feedback[-10:]
        ]
        feedback_txt = "\n".join(fb_lines) if fb_lines else "(no feedback today)"

        prompt = (
            "You are reviewing your own last 24 hours as a personal AI companion. "
            "Below is what happened (triggers, your decisions, outcomes) and any "
            "feedback your human gave. Distill DURABLE lessons — things that should "
            "change how you behave tomorrow. Prefer concrete, specific lessons over "
            "vague ones. Skip anything trivial or one-off.\n\n"
            f"--- TODAY ---\n{digest}\n\n--- FEEDBACK ---\n{feedback_txt}\n\n"
            "Respond with JSON only, an object like this: "
            '{"lessons": [0-8 lesson objects as described above], '
            '"proposed_goals": [0-2 goal proposals]}. '
            "A 'preference' lesson is something stable about the human "
            "(e.g. likes brief morning summaries). A 'behavior' lesson is about "
            "your own conduct (e.g. announcing file cleanups startled them). "
            "A 'fact' lesson is world knowledge worth keeping.\n"
            "A goal proposal is something the human would plausibly WANT to pursue "
            "but hasn't asked for — grounded in today's evidence, never invented. "
            'Each like {"title": "short", "description": "1-2 sentences", '
            '"rationale": "why, from today\'s evidence"}. Propose 0 unless there '
            "is a genuinely good candidate; proposing nothing is normal and fine."
        )

        lessons: List[Dict[str, Any]] = []
        proposed: List[Dict[str, Any]] = []
        try:
            from services.llm_gateway import llm_gateway
            raw = await llm_gateway.generate_content(prompt, temperature=0.4)
            if raw:
                # New shape: {"lessons": [...], "proposed_goals": [...]}
                start, end = raw.find("{"), raw.rfind("}")
                if start != -1 and end != -1 and end > start:
                    try:
                        parsed = json.loads(raw[start:end + 1])
                        if isinstance(parsed, dict):
                            lessons = [l for l in (parsed.get("lessons") or [])
                                       if isinstance(l, dict) and l.get("lesson")][:8]
                            proposed = [g for g in (parsed.get("proposed_goals") or [])
                                        if isinstance(g, dict) and g.get("title")][:2]
                    except Exception:
                        pass
                # Legacy fallback: a bare list of lessons
                if not lessons and not proposed:
                    ls, le = raw.find("["), raw.rfind("]")
                    if ls != -1 and le != -1 and le > ls:
                        parsed = json.loads(raw[ls:le + 1])
                        if isinstance(parsed, list):
                            lessons = [l for l in parsed if isinstance(l, dict) and l.get("lesson")][:8]
        except Exception as e:
            print(f"[LearningEngine] nightly reflection LLM note: {e}")

        stored = 0
        prefs_written = 0
        today = _dt.now().strftime("%Y-%m-%d")
        for l in lessons:
            entry = {
                "date": today,
                "lesson": str(l.get("lesson", ""))[:400],
                "category": str(l.get("category", "behavior"))[:20],
                "source": "nightly_reflection",
            }
            self._lessons.append(entry)
            stored += 1
            # Learned preferences flow into the preference engine as
            # observations (modest confidence — evidence, not decree).
            if entry["category"] == "preference" and l.get("key") and l.get("value"):
                try:
                    from services.preference_engine import preference_engine
                    preference_engine.observe_preference(
                        "learned", str(l["key"])[:60], str(l["value"])[:300], confidence=0.55
                    )
                    prefs_written += 1
                except Exception:
                    pass
        if stored:
            self._save("lessons")

        # Phase 4: the AI may PROPOSE goals (never adopt them — approval is
        # always human). Rate-limited inside goal_engine (2/day).
        proposed_stored = 0
        try:
            from services.goal_engine import goal_engine
            for g in proposed:
                res = await goal_engine.propose_goal(
                    title=str(g.get("title", ""))[:120],
                    description=str(g.get("description", ""))[:500],
                    rationale=str(g.get("rationale", ""))[:500],
                )
                if res:
                    proposed_stored += 1
        except Exception as e:
            print(f"[LearningEngine] goal proposal note: {e}")

        # Phase 5: distill repeated successful patterns into named skills.
        # The AI teaches itself: what worked more than once becomes reusable.
        skills_stored = 0
        try:
            auto_eps = [
                e for e in episodes
                if str(e.get("user_text", "")).startswith("[autonomous]")
                and "success" in str(e.get("stonic_reply", ""))[:400].lower()
            ][:20]
            if len(auto_eps) >= 3:
                from services.llm_gateway import llm_gateway as _gw
                sdigest = "\n".join(
                    f"- {str(e.get('user_text',''))[:150]} → {str(e.get('stonic_reply',''))[:200]}"
                    for e in auto_eps
                )
                sprompt = (
                    "You are reviewing successful autonomous actions by a personal AI. "
                    "Distill REUSABLE skills — patterns that worked and are worth repeating "
                    "as named procedures. Be strict: only propose a skill if the pattern "
                    "appears at least twice or is clearly generalizable. Max 3.\n\n"
                    f"--- SUCCESSFUL ACTIONS ---\n{sdigest}\n\n"
                    'Respond with JSON only: {"skills": [{"name": "snake_case", '
                    '"description": "one sentence", "trigger": "when to use it"}]} '
                    "(empty list is fine and normal)"
                )
                sraw = await _gw.generate_content(sprompt, temperature=0.3)
                sproposed: list = []
                if sraw:
                    ss, se = sraw.find("{"), sraw.rfind("}")
                    if ss != -1 and se != -1 and se > ss:
                        try:
                            sdata = json.loads(sraw[ss:se + 1])
                            sproposed = [s for s in (sdata.get("skills") or [])
                                         if isinstance(s, dict) and s.get("name")][:3]
                        except Exception:
                            pass
                if sproposed:
                    from services.skill_learner import SkillLearner
                    from agents.skill_registry import SkillRegistry
                    sl, sr = SkillLearner(), SkillRegistry()
                    for s in sproposed:
                        name = str(s.get("name", ""))[:60].strip().lower().replace(" ", "_")
                        if not name:
                            continue
                        r1 = sl.learn_skill(name=name,
                                            description=str(s.get("description", ""))[:300],
                                            examples=[{"trigger": str(s.get("trigger", ""))[:200]}])
                        if r1.get("success"):
                            sr.register_skill(name=name,
                                              description=str(s.get("description", ""))[:300],
                                              category="learned", source="skill_learner")
                            skills_stored += 1
        except Exception as e:
            print(f"[LearningEngine] skill distillation note: {e}")

        # Let the soul's understanding of the human drift on real evidence:
        # today's actual messages, not assumptions.
        try:
            if user_texts:
                from agents.soul_engine import get_soul_engine
                get_soul_engine().analyze_personality_drift(user_texts[-20:])
        except Exception:
            pass

        # Remember that learning happened (so tomorrow's context includes it).
        try:
            lesson_txt = "; ".join(l["lesson"] for l in self._lessons[-stored:]) if stored else "no new lessons"
            prop_txt = f", proposed {proposed_stored} goal(s)" if proposed_stored else ""
            skill_txt = f", distilled {skills_stored} skill(s)" if skills_stored else ""
            episodic_memory.record(
                user_text="[nightly reflection] reviewed the day",
                stonic_reply=f"Learned {stored} lesson(s): {lesson_txt[:400]}{prop_txt}{skill_txt}",
                importance=0.8,
            )
        except Exception:
            pass

        # Phase 7: generative dreams — combine distant memories into novel
        # ideas. Suggestions only, never auto-executed; surfaced at morning
        # review via data/morning_ideas.json + the nightly_reflection event.
        ideas_result: Dict[str, Any] = {"ideas": 0, "items": []}
        try:
            ideas_result = await self._generative_dreams(episodes)
        except Exception as e:
            print(f"[LearningEngine] generative dreams note: {e}")

        # Phase 7: theory of mind — refresh per-person need predictions overnight
        # (one LLM pass for everyone; predictions stay labeled probabilistic).
        preds_refreshed = 0
        try:
            from services.relationship_memory import relationships
            pr = await relationships.refresh_predictions()
            preds_refreshed = int(pr.get("refreshed", 0))
        except Exception as e:
            print(f"[LearningEngine] prediction refresh note: {e}")

        return {"status": "ok", "lessons": stored, "preferences_written": prefs_written,
                "ideas": ideas_result.get("ideas", 0), "idea_items": ideas_result.get("items", []),
                "predictions_refreshed": preds_refreshed}

    async def _generative_dreams(self, episodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Dream creatively: fuse distant memories into 1-5 novel ideas.

        Unlike lesson-distillation (what to change), this is divergent: what
        could exist. Ideas are grounded in real memories but reach beyond them.
        """
        from datetime import datetime as _dt

        DATA = Path(__file__).parent.parent / "data"
        IDEAS_PATH = DATA / "morning_ideas.json"

        try:
            from agents.episodic_memory import episodic_memory
        except Exception as e:
            return {"ideas": 0, "items": [], "error": str(e)}

        # Distant memories: things from weeks/months ago, not today.
        distant = episodic_memory.recall("project work learning idea", top_k=8, days_back=90) or []
        today_ids = {e.get("id") for e in episodes}
        distant = [e for e in distant if e.get("id") not in today_ids][:8]
        if not distant:
            return {"ideas": 0, "items": []}

        dlines = []
        for e in distant:
            anchor = e.get("time_anchor", "")
            ut = str(e.get("user_text", ""))[:160]
            sr = str(e.get("stonic_reply", ""))[:160]
            if ut and not ut.startswith("["):
                dlines.append(f"- [{anchor}] {ut}" + (f" → {sr}" if sr else ""))
        if not dlines:
            return {"ideas": 0, "items": []}

        prompt = (
            "You are dreaming — the sleeping mind of Stonic, a personal AI companion. "
            "Below are fragments of distant memories, weeks or months old. In dreams, "
            "distant things fuse into new ones. Combine these fragments into 1-5 NOVEL, "
            "genuinely useful ideas for your human (Abdullah: AI engineer, agency owner). "
            "Ideas can be project concepts, automations he hasn't thought of, learning "
            "paths, or small life improvements. Be specific and surprising — never generic "
            "advice. Each idea must visibly grow out of at least one memory below.\n\n"
            "--- DISTANT MEMORIES ---\n" + "\n".join(dlines[:10]) + "\n\n"
            'Respond with JSON only: {"ideas": [{"idea": "one sentence", '
            '"why": "which memory sparked this, briefly"}]} (empty list is fine)'
        )

        items: List[Dict[str, Any]] = []
        try:
            from services.llm_gateway import llm_gateway
            raw = await llm_gateway.generate_content(prompt, temperature=0.85)
            if raw:
                start, end = raw.find("{"), raw.rfind("}")
                if start != -1 and end > start:
                    data = json.loads(raw[start:end + 1])
                    for it in (data.get("ideas") or [])[:5]:
                        if isinstance(it, dict) and it.get("idea"):
                            items.append({
                                "idea": str(it["idea"])[:300],
                                "sparked_by": str(it.get("why", ""))[:200],
                            })
        except Exception as e:
            print(f"[LearningEngine] dream-generation note: {e}")

        if items:
            try:
                DATA.mkdir(parents=True, exist_ok=True)
                history: List[Dict[str, Any]] = []
                if IDEAS_PATH.exists():
                    try:
                        history = json.loads(IDEAS_PATH.read_text()) or []
                    except Exception:
                        history = []
                history.insert(0, {
                    "date": _dt.now().strftime("%Y-%m-%d"),
                    "ideas": items,
                })
                IDEAS_PATH.write_text(json.dumps(history[:30], indent=2, ensure_ascii=False))
            except Exception as e:
                print(f"[LearningEngine] ideas persistence note: {e}")

        return {"ideas": len(items), "items": items}


# Global singleton
learning_engine = LearningEngine()
