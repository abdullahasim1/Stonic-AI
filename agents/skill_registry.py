"""
Stonic Skill Registry v1.0 — Living, Expandable Capability System

Tracks skills, auto-discovers patterns, supports user-taught skills,
skill chaining, and contextual suggestions.
"""

import time
import json
import sqlite3
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime


class SkillRegistry:
    """
    A living skill system that:
    - Auto-discovers skills from successful tool executions
    - Supports user-taught conversational macros
    - Tracks skill analytics (success rate, usage count, last used)
    - Suggests skills contextually based on time/activity
    - Supports skill chaining for complex workflows
    """

    def __init__(self):
        self._init_db()

    def _get_conn(self):
        from agents.memory_db import memory_db
        return memory_db._get_conn()

    def _init_db(self):
        """Initialize skill registry tables in the main memory database."""
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT DEFAULT '',
                    category TEXT DEFAULT 'general',
                    trigger_patterns TEXT DEFAULT '[]',
                    parameters TEXT DEFAULT '{}',
                    source TEXT DEFAULT 'system',
                    success_count INTEGER DEFAULT 0,
                    failure_count INTEGER DEFAULT 0,
                    total_calls INTEGER DEFAULT 0,
                    avg_response_time_ms REAL DEFAULT 0,
                    last_used_at REAL DEFAULT 0,
                    created_at REAL DEFAULT 0,
                    version INTEGER DEFAULT 1,
                    enabled INTEGER DEFAULT 1
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS skill_chains (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chain_name TEXT UNIQUE NOT NULL,
                    description TEXT DEFAULT '',
                    steps TEXT DEFAULT '[]',
                    trigger_patterns TEXT DEFAULT '[]',
                    success_count INTEGER DEFAULT 0,
                    created_at REAL DEFAULT 0,
                    enabled INTEGER DEFAULT 1
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS skill_suggestions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_name TEXT NOT NULL,
                    context TEXT DEFAULT '',
                    reason TEXT DEFAULT '',
                    suggested_at REAL DEFAULT 0,
                    accepted INTEGER DEFAULT 0
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS skill_failures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    skill_name TEXT NOT NULL,
                    error_message TEXT DEFAULT '',
                    command TEXT DEFAULT '',
                    timestamp REAL DEFAULT 0
                )
            """)
            conn.commit()
        
        # Migrate data from old skill_registry.db if it exists
        self._migrate_old_data()

    def _migrate_old_data(self):
        """Migrate data from old skill_registry.db to main memory database."""
        old_db_path = Path(__file__).parent.parent / "data" / "skill_registry.db"
        if not old_db_path.exists():
            return
        
        try:
            old_conn = sqlite3.connect(str(old_db_path))
            old_conn.row_factory = sqlite3.Row
            new_conn = self._get_conn()
            
            # Migrate skills table
            try:
                old_skills = old_conn.execute("SELECT * FROM skills").fetchall()
                for skill in old_skills:
                    new_conn.execute(
                        """INSERT OR IGNORE INTO skills (name, description, category, trigger_patterns, parameters, source, success_count, failure_count, total_calls, avg_response_time_ms, last_used_at, created_at, version, enabled)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (skill["name"], skill["description"], skill["category"], skill["trigger_patterns"], skill["parameters"], skill["source"], skill["success_count"], skill["failure_count"], skill["total_calls"], skill["avg_response_time_ms"], skill["last_used_at"], skill["created_at"], skill["version"], skill["enabled"])
                    )
            except Exception:
                pass
            
            # Migrate skill_chains table
            try:
                old_chains = old_conn.execute("SELECT * FROM skill_chains").fetchall()
                for chain in old_chains:
                    new_conn.execute(
                        """INSERT OR IGNORE INTO skill_chains (chain_name, description, steps, trigger_patterns, success_count, created_at, enabled)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (chain["chain_name"], chain["description"], chain["steps"], chain["trigger_patterns"], chain["success_count"], chain["created_at"], chain["enabled"])
                    )
            except Exception:
                pass
            
            # Migrate skill_suggestions table
            try:
                old_suggestions = old_conn.execute("SELECT * FROM skill_suggestions").fetchall()
                for sug in old_suggestions:
                    new_conn.execute(
                        """INSERT OR IGNORE INTO skill_suggestions (skill_name, context, reason, suggested_at, accepted)
                           VALUES (?, ?, ?, ?, ?)""",
                        (sug["skill_name"], sug["context"], sug["reason"], sug["suggested_at"], sug["accepted"])
                    )
            except Exception:
                pass
            
            # Migrate skill_failures table
            try:
                old_failures = old_conn.execute("SELECT * FROM skill_failures").fetchall()
                for fail in old_failures:
                    new_conn.execute(
                        """INSERT OR IGNORE INTO skill_failures (skill_name, error_message, command, timestamp)
                           VALUES (?, ?, ?, ?)""",
                        (fail["skill_name"], fail["error_message"], fail["command"], fail["timestamp"])
                    )
            except Exception:
                pass
            
            new_conn.commit()
            old_conn.close()
            new_conn.close()
            
            # Rename old database to .bak
            old_db_path.rename(old_db_path.with_suffix(".db.bak"))
        except Exception as e:
            print(f"[SkillRegistry] Migration note: {e}")

    # ==========================================
    # SKILL REGISTRATION & MANAGEMENT
    # ==========================================

    def register_skill(self, name: str, description: str = "", category: str = "general",
                       trigger_patterns: List[str] = None, parameters: Dict = None,
                       source: str = "system") -> bool:
        """Register a new skill or update existing one."""
        try:
            with self._get_conn() as conn:
                existing = conn.execute("SELECT id FROM skills WHERE name = ?", (name,)).fetchone()
                now = time.time()
                if existing:
                    conn.execute(
                        "UPDATE skills SET description = ?, category = ?, trigger_patterns = ?, parameters = ?, source = ? WHERE name = ?",
                        (description, category, json.dumps(trigger_patterns or []),
                         json.dumps(parameters or {}), source, name)
                    )
                else:
                    conn.execute(
                        """INSERT INTO skills (name, description, category, trigger_patterns, parameters, source, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (name, description, category, json.dumps(trigger_patterns or []),
                         json.dumps(parameters or {}), source, now)
                    )
                return True
        except Exception as e:
            print(f"Skill registration error: {e}")
            return False

    def record_skill_execution(self, name: str, success: bool, response_time_ms: float = 0,
                                error_message: str = "", command: str = ""):
        """Record a skill execution for analytics."""
        try:
            with self._get_conn() as conn:
                now = time.time()
                if success:
                    conn.execute(
                        """UPDATE skills SET
                           success_count = success_count + 1,
                           total_calls = total_calls + 1,
                           avg_response_time_ms = CASE
                               WHEN total_calls = 0 THEN ? ELSE (avg_response_time_ms * total_calls + ?) / (total_calls + 1)
                           END,
                           last_used_at = ?
                           WHERE name = ?""",
                        (response_time_ms, response_time_ms, now, name)
                    )
                else:
                    conn.execute(
                        "UPDATE skills SET failure_count = failure_count + 1, total_calls = total_calls + 1 WHERE name = ?",
                        (name,)
                    )
                    conn.execute(
                        "INSERT INTO skill_failures (skill_name, error_message, command, timestamp) VALUES (?, ?, ?, ?)",
                        (name, error_message, command, now)
                    )
        except Exception:
            pass

    def auto_register_from_execution(self, tool_name: str, command: str, success: bool,
                                      response_time_ms: float = 0):
        """Auto-register a skill from successful tool execution pattern."""
        try:
            with self._get_conn() as conn:
                existing = conn.execute("SELECT id FROM skills WHERE name = ?", (tool_name,)).fetchone()
                now = time.time()

                if existing:
                    # Update existing skill
                    if success:
                        conn.execute(
                            """UPDATE skills SET
                               success_count = success_count + 1,
                               total_calls = total_calls + 1,
                               last_used_at = ?
                               WHERE name = ?""",
                            (now, tool_name)
                        )
                    else:
                        conn.execute(
                            "UPDATE skills SET failure_count = failure_count + 1, total_calls = total_calls + 1 WHERE name = ?",
                            (tool_name,)
                        )
                else:
                    # Auto-register new skill from pattern
                    trigger = command.lower().strip()[:100]
                    conn.execute(
                        """INSERT INTO skills (name, description, category, trigger_patterns, source, created_at, success_count, total_calls, last_used_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                        (tool_name, f"Auto-discovered from: {trigger}", "auto_discovered",
                         json.dumps([trigger]), "auto_discovery", now, 1 if success else 0, now)
                    )
        except Exception:
            pass

    def get_skill(self, name: str) -> Optional[Dict]:
        """Get a skill by name."""
        try:
            with self._get_conn() as conn:
                row = conn.execute("SELECT * FROM skills WHERE name = ?", (name,)).fetchone()
                return dict(row) if row else None
        except Exception:
            return None

    def get_all_skills(self, enabled_only: bool = True) -> List[Dict]:
        """Get all registered skills."""
        try:
            with self._get_conn() as conn:
                query = "SELECT * FROM skills"
                if enabled_only:
                    query += " WHERE enabled = 1"
                query += " ORDER BY total_calls DESC"
                return [dict(r) for r in conn.execute(query).fetchall()]
        except Exception:
            return []

    def get_top_skills(self, limit: int = 10) -> List[Dict]:
        """Get most frequently used skills."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM skills WHERE enabled = 1 ORDER BY total_calls DESC LIMIT ?",
                    (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
        except Exception:
            return []

    # ==========================================
    # USER-TAUGHT SKILLS
    # ==========================================

    def teach_skill(self, name: str, trigger_phrase: str, action_steps: List[Dict],
                    description: str = "", category: str = "user_taught") -> bool:
        """
        Teach Stonic a new skill from user instruction.

        Args:
            name: Skill name (e.g., "night_coding_mode")
            trigger_phrase: What the user says to activate it (e.g., "night coding")
            action_steps: List of actions to perform, e.g.:
                [{"tool": "control_media", "params": {"action": "play_pause"}},
                 {"tool": "run_shell", "params": {"command": "gsettings set org.gnome.desktop.interface gtk-theme 'Dark'"}}
                ]
            description: What the skill does
            category: user_taught | reflection (dream-learned)
        """
        return self.register_skill(
            name=name,
            description=description or f"Skill: {trigger_phrase}",
            category=category,
            trigger_patterns=[trigger_phrase.lower()],
            parameters={"steps": action_steps},
            source=category
        )

    def get_user_taught_skills(self) -> List[Dict]:
        """Get all user-taught skills."""
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM skills WHERE source = 'user_taught' AND enabled = 1 ORDER BY created_at DESC"
                ).fetchall()
                return [dict(r) for r in rows]
        except Exception:
            return []

    # Pattern cache for user-taught skills
    _pattern_cache: Dict[str, List[tuple]] = {}
    _PATTERN_CACHE_TTL = 300  # 5 minutes
    
    def match_user_taught_skill(self, command: str) -> Optional[Dict]:
        """Check if a command matches any user-taught skill trigger with pattern caching."""
        cmd_lower = command.lower().strip()
        now = time.time()
        
        # Check cache
        cache_key = "user_taught_patterns"
        if cache_key in self._pattern_cache:
            cached_time, cached_patterns = self._pattern_cache[cache_key]
            if now - cached_time < self._PATTERN_CACHE_TTL:
                for skill_dict, patterns in cached_patterns:
                    for pattern in patterns:
                        if pattern in cmd_lower or cmd_lower in pattern:
                            return skill_dict
                return None
        
        try:
            with self._get_conn() as conn:
                rows = conn.execute(
                    "SELECT * FROM skills WHERE source = 'user_taught' AND enabled = 1"
                ).fetchall()
                
                # Build cache
                patterns_list = []
                for row in rows:
                    skill_dict = dict(row)
                    patterns = json.loads(row["trigger_patterns"])
                    patterns_list.append((skill_dict, patterns))
                
                self._pattern_cache[cache_key] = (now, patterns_list)
                
                for skill_dict, patterns in patterns_list:
                    for pattern in patterns:
                        if pattern in cmd_lower or cmd_lower in pattern:
                            return skill_dict
        except Exception:
            pass
        return None

    # ==========================================
    # SKILL CHAINING
    # ==========================================

    def create_skill_chain(self, chain_name: str, steps: List[Dict],
                           trigger_patterns: List[str] = None,
                           description: str = "") -> bool:
        """
        Create a skill chain — a sequence of skills executed in order.
        
        Args:
            chain_name: Name of the chain (e.g., "morning_routine")
            steps: Ordered list of skills to execute:
                [{"skill": "system_info"}, {"skill": "open_app", "params": {"app_name": "firefox"}}]
            trigger_patterns: Phrases that activate this chain
            description: What the chain does
        """
        try:
            with self._get_conn() as conn:
                now = time.time()
                conn.execute(
                    """INSERT OR REPLACE INTO skill_chains (chain_name, description, steps, trigger_patterns, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (chain_name, description, json.dumps(steps),
                     json.dumps(trigger_patterns or []), now)
                )
                return True
        except Exception:
            return False

    def get_skill_chains(self) -> List[Dict]:
        """Get all skill chains."""
        try:
            with self._get_conn() as conn:
                return [dict(r) for r in conn.execute(
                    "SELECT * FROM skill_chains WHERE enabled = 1 ORDER BY success_count DESC"
                ).fetchall()]
        except Exception:
            return []

    def match_skill_chain(self, command: str) -> Optional[Dict]:
        """Check if a command matches any skill chain trigger."""
        cmd_lower = command.lower().strip()
        try:
            with self._get_conn() as conn:
                rows = conn.execute("SELECT * FROM skill_chains WHERE enabled = 1").fetchall()
                for row in rows:
                    patterns = json.loads(row["trigger_patterns"])
                    for pattern in patterns:
                        if pattern in cmd_lower:
                            return dict(row)
        except Exception:
            pass
        return None

    def record_chain_execution(self, chain_name: str, success: bool):
        """Record a skill chain execution."""
        try:
            with self._get_conn() as conn:
                if success:
                    conn.execute(
                        "UPDATE skill_chains SET success_count = success_count + 1 WHERE chain_name = ?",
                        (chain_name,)
                    )
        except Exception:
            pass

    # ==========================================
    # CONTEXTUAL SUGGESTIONS
    # ==========================================

    def suggest_contextual_skills(self, hour: int = None, recent_commands: List[str] = None) -> List[Dict]:
        """Suggest skills based on time of day and recent activity."""
        if hour is None:
            hour = datetime.now().hour

        suggestions = []
        try:
            with self._get_conn() as conn:
                # Time-based suggestions
                if hour >= 23 or hour <= 4:
                    # Late night: suggest focus/productivity skills
                    rows = conn.execute(
                        """SELECT * FROM skills WHERE enabled = 1 AND
                           (category = 'productivity' OR name LIKE '%focus%' OR name LIKE '%dnd%')
                           ORDER BY success_count DESC LIMIT 3"""
                    ).fetchall()
                    suggestions.extend([dict(r) for r in rows])

                elif hour >= 5 and hour <= 9:
                    # Morning: suggest briefing, system check
                    rows = conn.execute(
                        """SELECT * FROM skills WHERE enabled = 1 AND
                           (name LIKE '%briefing%' OR name LIKE '%system%' OR name LIKE '%info%')
                           ORDER BY success_count DESC LIMIT 3"""
                    ).fetchall()
                    suggestions.extend([dict(r) for r in rows])

                # Pattern-based suggestions from recent commands
                if recent_commands:
                    recent_text = " ".join(recent_commands).lower()
                    if "phone" in recent_text or "mobile" in recent_text:
                        rows = conn.execute(
                            """SELECT * FROM skills WHERE enabled = 1 AND
                               (name LIKE '%phone%' OR name LIKE '%adb%' OR name LIKE '%whatsapp%')
                               ORDER BY total_calls DESC LIMIT 2"""
                        ).fetchall()
                        suggestions.extend([dict(r) for r in rows])

                    if "music" in recent_text or "play" in recent_text:
                        rows = conn.execute(
                            """SELECT * FROM skills WHERE enabled = 1 AND
                               (name LIKE '%media%' OR name LIKE '%music%' OR name LIKE '%play%')
                               ORDER BY total_calls DESC LIMIT 2"""
                        ).fetchall()
                        suggestions.extend([dict(r) for r in rows])

                # Frequently used but not recently used (rediscovery)
                rows = conn.execute(
                    """SELECT * FROM skills WHERE enabled = 1 AND total_calls > 5
                       AND (last_used_at < ? OR last_used_at = 0)
                       ORDER BY total_calls DESC LIMIT 3""",
                    (time.time() - 86400,)  # Not used in 24 hours
                ).fetchall()
                suggestions.extend([dict(r) for r in rows])

        except Exception:
            pass

        # Deduplicate
        seen = set()
        unique = []
        for s in suggestions:
            if s["name"] not in seen:
                seen.add(s["name"])
                unique.append(s)
        return unique[:5]

    def record_suggestion(self, skill_name: str, context: str, reason: str):
        """Record a skill suggestion for analytics."""
        try:
            with self._get_conn() as conn:
                conn.execute(
                    "INSERT INTO skill_suggestions (skill_name, context, reason, suggested_at) VALUES (?, ?, ?, ?)",
                    (skill_name, context, reason, time.time())
                )
        except Exception:
            pass

    # ==========================================
    # SKILL ANALYTICS
    # ==========================================

    def get_analytics(self) -> Dict:
        """Get skill system analytics."""
        try:
            with self._get_conn() as conn:
                total_skills = conn.execute("SELECT COUNT(*) as c FROM skills").fetchone()["c"]
                total_calls = conn.execute("SELECT COALESCE(SUM(total_calls), 0) as c FROM skills").fetchone()["c"]
                total_success = conn.execute("SELECT COALESCE(SUM(success_count), 0) as c FROM skills").fetchone()["c"]
                total_failures = conn.execute("SELECT COALESCE(SUM(failure_count), 0) as c FROM skills").fetchone()["c"]
                user_taught = conn.execute("SELECT COUNT(*) as c FROM skills WHERE source = 'user_taught'").fetchone()["c"]
                auto_discovered = conn.execute("SELECT COUNT(*) as c FROM skills WHERE source = 'auto_discovery'").fetchone()["c"]
                total_chains = conn.execute("SELECT COUNT(*) as c FROM skill_chains").fetchone()["c"]

                # Top failure reasons
                top_failures = conn.execute(
                    """SELECT skill_name, error_message, COUNT(*) as count
                       FROM skill_failures GROUP BY skill_name, error_message
                       ORDER BY count DESC LIMIT 5"""
                ).fetchall()

                success_rate = (total_success / total_calls * 100) if total_calls > 0 else 0

                return {
                    "total_skills": total_skills,
                    "total_executions": total_calls,
                    "success_rate": round(success_rate, 1),
                    "total_success": total_success,
                    "total_failures": total_failures,
                    "user_taught_skills": user_taught,
                    "auto_discovered_skills": auto_discovered,
                    "total_chains": total_chains,
                    "top_failures": [dict(r) for r in top_failures],
                }
        except Exception:
            return {}

    def get_skill_prompt_context(self) -> str:
        """Get a string of top skills for system prompt injection."""
        top = self.get_top_skills(limit=8)
        if not top:
            return ""

        lines = ["Available Skills (auto-managed):"]
        for s in top:
            success_rate = (s["success_count"] / s["total_calls"] * 100) if s["total_calls"] > 0 else 0
            lines.append(f"- {s['name']}: {s['description']} (success: {success_rate:.0f}%)")
        return "\n".join(lines)

    # ==========================================================================
    # SKILL REFLECTION — self-learning from recent command history
    # ==========================================================================

    async def reflect_and_learn(self) -> dict:
        """
        Dream-cycle skill reflection: analyze recent command history with the
        LLM and let Stonic propose new/updated skills from patterns.

        Flow:
          1. Pull recent failed + successful tool executions from memory task log
          2. Ask the LLM to detect repeated patterns worth turning into skills
          3. Register proposed skills (marked source='reflection') — Stonic
             reports what she learned the next morning via proactive message.

        All LLM-generated — no canned skill templates.
        """
        import json as _json
        try:
            from agents.memory_db import memory_db
            from services.llm_gateway import llm_gateway
        except Exception:
            return {"success": False, "learned": 0}

        try:
            # 1. Recent task history (last 24h-ish window)
            tasks = memory_db.get_task_history(limit=40) or []
            if not tasks:
                return {"success": True, "learned": 0, "note": "no history"}

            # 2. Existing skills so we don't duplicate
            existing = {s["name"].lower() for s in self.get_all_skills(enabled_only=False) or []}

            # 3. Ask the LLM what patterns deserve to become skills
            history_text = "\n".join(
                f"- {t.get('agent','?')} ran {t.get('command','')[:80]} → {t.get('result','')[:40]}"
                for t in tasks[:35]
            )
            existing_text = ", ".join(sorted(existing)[:30]) or "none"
            prompt = (
                "You are a skill-learning engine for an AI assistant. Given recent "
                "command history and existing skills, identify UP TO 2 recurring "
                "patterns worth registering as new skills. A skill = {name, "
                "trigger_phrase, description}. Only propose genuinely recurring "
                "patterns (seen 2+ times or clearly valuable), never duplicates of "
                "existing skills.\n\n"
                f"EXISTING SKILLS: {existing_text}\n\n"
                f"RECENT HISTORY:\n{history_text}\n\n"
                'Return ONLY JSON: {"skills": [{"name": "...", "trigger_phrase": '
                '"...", "description": "..."}], "learned_summary": "one line"}'
            )
            raw = await llm_gateway.generate_content(prompt, temperature=0.4)
            if not raw:
                return {"success": True, "learned": 0, "note": "LLM unavailable — skipped silently"}

            try:
                js = raw[raw.index("{"):raw.rindex("}") + 1]
                parsed = _json.loads(js)
            except Exception:
                return {"success": True, "learned": 0, "note": "unparseable reflection"}

            # 4. Register learned skills (source='reflection')
            learned = 0
            learned_names = []
            for sk in (parsed.get("skills") or [])[:2]:
                name = str(sk.get("name", "")).strip().lower().replace(" ", "_")[:40]
                trigger = str(sk.get("trigger_phrase", "")).strip()[:100]
                desc = str(sk.get("description", "")).strip()[:150]
                if not name or not trigger or name in existing:
                    continue
                try:
                    self.teach_skill(
                        name=name,
                        trigger_phrase=trigger,
                        action_steps=[{"tool": "run_shell", "params": {"command": ""}}],  # placeholder — LLM routes at runtime
                        description=desc,
                        category="reflection",
                    )
                    learned += 1
                    learned_names.append(name)
                except Exception:
                    continue

            return {
                "success": True,
                "learned": learned,
                "skills": learned_names,
                "summary": str(parsed.get("learned_summary", ""))[:200],
            }

        except Exception as e:
            print(f"[SkillReflection] error: {e}")
            return {"success": False, "learned": 0, "error": str(e)}


# Singleton instance
skill_registry = SkillRegistry()
