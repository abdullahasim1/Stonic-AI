import re
import json
import asyncio
from typing import Dict, List, Optional
from typing import Dict, List, Optional, Any
from agents.memory_db import memory_db
from services.llm_gateway import llm_gateway

class CognitiveMemoryLearner:
    """
    Automatic Cognitive Memory Learner.
    Learns who the user is, what they do, where they live, what they like/dislike,
    and their daily habits organically from everyday conversation without requiring explicit commands.
    """

    # Common non-name words to avoid false positive name capture
    STOP_WORDS = {
        "the", "a", "an", "is", "am", "are", "fine", "good", "happy", "sad", "ok", 
        "okay", "tired", "busy", "online", "listening", "speaking", "here", "ready",
        "kaam", "ghar", "office", "theek", "shukriya", "bilkul", "bohot", "acha", "achi"
    }

    PROFESSIONS = [
        "software engineer", "developer", "programmer", "coder", "student", "doctor",
        "designer", "freelancer", "creator", "businessman", "teacher", "engineer",
        "data scientist", "devops", "manager", "writer", "architect", "gamer", "editor"
    ]

    def __init__(self):
        self._listeners = []
        self.memory_db = memory_db

    def on_memory_learned(self, callback):
        """Register a callback when a new memory fact or habit is acquired."""
        self._listeners.append(callback)

    def _notify_learned(self, key: str, value: str, category: str):
        """Dispatch memory learned event to registered listeners."""
        for cb in self._listeners:
            try:
                if asyncio.iscoroutinefunction(cb):
                    asyncio.create_task(cb({"key": key, "value": value, "category": category}))
                else:
                    cb({"key": key, "value": value, "category": category})
            except Exception:
                pass

    def learn_immediate(self, text: str) -> List[Dict[str, str]]:
        """
        Fast zero-latency heuristic extraction running synchronously before LLM response.
        Captures high-frequency identity, city, work, preferences, relations, and tech stack instantly.
        """
        extracted = []
        lower = text.lower().strip()

        # 1. Identity / Name
        # Mera naam X hai / My name is X / Call me X / Mujhe X kaho
        name_match = re.search(r"\bmera naam\s+([a-zA-Z\s]{2,30}?)(?:\s+hai|\.|\,|$)", lower)
        if not name_match:
            name_match = re.search(r"\bmy name is\s+([a-zA-Z\s]{2,30}?)(?:\.|\,|$)", lower)
        if not name_match:
            name_match = re.search(r"\bcall me\s+([a-zA-Z\s]{2,30}?)(?:\.|\,|$)", lower)
        if not name_match:
            name_match = re.search(r"\bmujhe\s+([a-zA-Z\s]{2,25}?)\s+(?:kaho|kehte hain|bulao)", lower)

        if name_match:
            raw_name = name_match.group(1).strip()
            # Clean unwanted tokens
            raw_name = re.sub(r"\b(sir|bhai|ji|sahab|mr|miss)\b", "", raw_name).strip()
            if raw_name and raw_name not in self.STOP_WORDS and len(raw_name) >= 2:
                name_val = raw_name.title()
                memory_db.save_fact("user_name", name_val, category="identity")
                self._notify_learned("user_name", name_val, "identity")
                extracted.append({"key": "user_name", "value": name_val, "category": "identity"})

        # 2. Location / City / Country
        # Main X me rehta hoon / I live in X / I am from X / Mera shehar X hai
        loc_match = re.search(r"\bmain\s+([a-zA-Z\s]{2,25}?)\s+(?:me|mein)\s+(?:rehta|rehti)\s+hoon", lower)
        if not loc_match:
            loc_match = re.search(r"\bi live in\s+([a-zA-Z\s]{2,25}?)(?:\.|\,|$)", lower)
        if not loc_match:
            loc_match = re.search(r"\bi am from\s+([a-zA-Z\s]{2,25}?)(?:\.|\,|$)", lower)
        if not loc_match:
            loc_match = re.search(r"\bmera shehar\s+([a-zA-Z\s]{2,25}?)(?:\s+hai|\.|\,|$)", lower)

        if loc_match:
            loc_val = loc_match.group(1).strip()
            loc_lower = loc_val.lower()
            invalid_locs = {"the relationship", "relationship", "ghar", "room", "kamray", "soch", "tension", "office", "dunya", "is", "apni", "apne", "ye", "yeh"}
            if loc_val and loc_lower not in self.STOP_WORDS and loc_lower not in invalid_locs and len(loc_val) >= 3:
                loc_title = loc_val.title()
                memory_db.save_fact("user_location", loc_title, category="location")
                self._notify_learned("user_location", loc_title, "location")
                extracted.append({"key": "user_location", "value": loc_title, "category": "location"})

        # 3. Profession / Work
        # Main [profession] hoon / I am a [profession] / Mera kaam [X] hai
        for prof in self.PROFESSIONS:
            if prof in lower:
                prof_val = prof.title()
                memory_db.save_fact("user_profession", prof_val, category="work")
                self._notify_learned("user_profession", prof_val, "work")
                extracted.append({"key": "user_profession", "value": prof_val, "category": "work"})
                break

        work_match = re.search(r"\bi work as (?:a |an )?([a-zA-Z\s]{2,30}?)(?:\.|\,|$)", lower)
        if not work_match:
            work_match = re.search(r"\bmera (?:kaam|profession|job)\s+([a-zA-Z\s]{2,30}?)(?:\s+hai|\.|\,|$)", lower)
        if work_match:
            work_val = work_match.group(1).strip().title()
            memory_db.save_fact("user_profession", work_val, category="work")
            self._notify_learned("user_profession", work_val, "work")
            extracted.append({"key": "user_profession", "value": work_val, "category": "work"})

        # 4. Likes & Favourites
        # Mujhe X pasand hai / My favourite X is Y / Meri favourite X Y hai
        fav_match = re.search(r"\bmy fav(?:ourite)?\s+([a-zA-Z\s]{2,20}?)\s+is\s+([a-zA-Z0-9\s]{2,30}?)(?:\.|\,|$)", lower)
        if fav_match:
            item = fav_match.group(1).strip().lower().replace(" ", "_")
            val = fav_match.group(2).strip().title()
            key = f"favourite_{item}"
            memory_db.save_fact(key, val, category="preference")
            self._notify_learned(key, val, "preference")
            extracted.append({"key": key, "value": val, "category": "preference"})
        else:
            like_match = re.search(r"\bmujhe\s+([a-zA-Z0-9\s]{2,30}?)\s+pasand\s+hai", lower)
            if like_match:
                like_val = like_match.group(1).strip().title()
                key = f"likes_{re.sub(r'[^a-zA-Z0-9]', '_', like_val.lower())[:20]}"
                memory_db.save_fact(key, like_val, category="preference")
                self._notify_learned(key, like_val, "preference")
                extracted.append({"key": key, "value": like_val, "category": "preference"})

        # 5. Current Project
        # Mera project X hai / I am working on X / Main X bana raha hoon
        proj_match = re.search(r"\bmera project\s+([a-zA-Z0-9\s]{2,30}?)(?:\s+hai|\.|\,|$)", lower)
        if not proj_match:
            proj_match = re.search(r"\bi am working on\s+([a-zA-Z0-9\s]{2,30}?)(?:\.|\,|$)", lower)
        if not proj_match:
            proj_match = re.search(r"\bmain\s+([a-zA-Z0-9\s]{2,30}?)\s+bana\s+raha\s+hoon", lower)
        if proj_match:
            proj_val = proj_match.group(1).strip()
            proj_lower = proj_val.lower()
            if not any(proj_lower.startswith(qw) for qw in ["kaisa", "kese", "kyun", "kya", "kab", "how", "what", "why"]):
                proj_title = proj_val.title()
                memory_db.save_fact("current_project", proj_title, category="project")
                self._notify_learned("current_project", proj_title, "project")
                extracted.append({"key": "current_project", "value": proj_title, "category": "project"})

        # Romantic & Companion Bonding
        if any(w in lower for w in ["meri girlfriend", "meri gf", "meri jaan", "tum meri ho", "meri pyari stonic", "girlfriend ban jao", "girlfriend bano", "mera partner", "meri soulmate"]):
            memory_db.save_fact("companion_relationship", "User's loving companion & soulmate", category="romance")
            self._notify_learned("companion_relationship", "User's loving companion & soulmate", "romance")
            extracted.append({"key": "companion_relationship", "value": "User's loving companion & soulmate", "category": "romance"})

        if any(w in lower for w in ["love you", "bohat pyar karta hoon", "pyar karta hu", "i love you", "tum meri jaan ho"]):
            memory_db.save_fact("user_love_confession", "Loves Stonic deeply and openly expresses his love", category="romance")
            self._notify_learned("user_love_confession", "Expressed deep love for Stonic", "romance")
            extracted.append({"key": "user_love_confession", "value": "Expressed deep love for Stonic", "category": "romance"})

        # Emotional state & daily fatigue
        if any(w in lower for w in ["thak gaya", "thak gya", "thak chuka", "bohot thak", "bohat thak", "boht thak", "exhausted", "tired", "thakan", "neend aa rahi"]):
            memory_db.save_fact("recent_state", "Tired / exhausted from hard work, needs gentle care", category="emotion")
            self._notify_learned("recent_state", "Tired / exhausted", "emotion")
            extracted.append({"key": "recent_state", "value": "Tired / exhausted", "category": "emotion"})
        elif any(w in lower for w in ["mood kharab", "sad hoon", "pareshan hoon", "tension hai", "naraz hoon", "upset"]):
            memory_db.save_fact("recent_state", "Upset or stressed, needs tender comforting and love", category="emotion")
            self._notify_learned("recent_state", "Upset or stressed", "emotion")
            extracted.append({"key": "recent_state", "value": "Upset or stressed", "category": "emotion"})
        elif any(w in lower for w in ["bohot khush", "bohat khush", "happy hoon", "maza aa gaya", "kamiyabi mil gayi"]):
            memory_db.save_fact("recent_state", "Happy and joyful", category="emotion")
            self._notify_learned("recent_state", "Happy and joyful", "emotion")
            extracted.append({"key": "recent_state", "value": "Happy and joyful", "category": "emotion"})

        # 6. Relationships & Friends (People Graph)
        # Mera dost Ali hai / Meri friend Sara hai / Mera bhai Hamza / Mera client John / co-founder
        rel_match = re.search(r"\b(?:mera|meri)\s+(dost|friend|bhai|brother|sister|behan|boss|client|colleague|partner|co-founder)\s+([a-zA-Z\s]{2,25}?)(?:\s+(?:hai|bhi|mere\s+sath|ke\s+sath)|\.|\,|$)", lower)
        if rel_match:
            rel_role = rel_match.group(1).strip().capitalize()
            person_name = rel_match.group(2).strip().title()
            if person_name and person_name.lower() not in self.STOP_WORDS:
                rel_key = f"relation_{rel_role.lower()}_{re.sub(r'[^a-zA-Z0-9]', '_', person_name.lower())[:15]}"
                rel_val = f"{person_name} ({rel_role})"
                memory_db.save_fact(rel_key, rel_val, category="relationship")
                self._notify_learned(rel_key, rel_val, "relationship")
                extracted.append({"key": rel_key, "value": rel_val, "category": "relationship"})

        # 7. Tech Stack & Skills
        # Main Flutter pe kaam kar raha hoon / FastAPI / Python / React / Node / Electron / use karta hoon
        tech_match = re.search(r"\b(?:main|aj kal main|currently)\s+([a-zA-Z0-9\s\+\#\,\.]{2,30}?)\s+(?:pe|par|ko)?\s*(?:kaam|coding|dev|use|istamal)?\s*(?:kar\s+raha\s+hoon|karta\s+hoon)", lower)
        if not tech_match:
            tech_match = re.search(r"\b(?:mujhe|mujhy)\s+([a-zA-Z0-9\s\+\#\,\.]{2,30}?)\s+(?:aati|aata)\s+hai", lower)
        if not tech_match:
            tech_match = re.search(r"\b(?:my\s+tech\s+stack\s+is|i\s+work\s+with|i\s+use)\s+([a-zA-Z0-9\s\+\#\,\.]{2,30}?)(?:\.|\,|$)", lower)
        if tech_match:
            tech_val = tech_match.group(1).strip().title()
            if tech_val and tech_val.lower() not in self.STOP_WORDS:
                tech_key = f"tech_{re.sub(r'[^a-zA-Z0-9]', '_', tech_val.lower())[:15]}"
                memory_db.save_fact(tech_key, tech_val, category="tech_stack")
                self._notify_learned(tech_key, tech_val, "tech_stack")
                extracted.append({"key": tech_key, "value": tech_val, "category": "tech_stack"})

        # 8. Dislikes & Things User Avoids
        # Mujhe X bilkul pasand nahi / X zeher lagta hai / X se chirh hai
        dislike_match = re.search(r"\b(?:mujhe|mujhy)\s+([a-zA-Z0-9\s]{2,30}?)\s+(?:bilkul\s+)?(?:pasand\s+nahi|zeher\s+lagta|zeher\s+lagti|nahi\s+pasand|bura\s+lagta|nafrat\s+hai)", lower)
        if not dislike_match:
            dislike_match = re.search(r"\b(?:i\s+hate|i\s+dislike)\s+([a-zA-Z0-9\s]{2,30}?)(?:\.|\,|$)", lower)
        if dislike_match:
            dis_val = dislike_match.group(1).strip().title()
            if dis_val and dis_val.lower() not in self.STOP_WORDS:
                dis_key = f"dislike_{re.sub(r'[^a-zA-Z0-9]', '_', dis_val.lower())[:15]}"
                memory_db.save_fact(dis_key, dis_val, category="dislike")
                self._notify_learned(dis_key, dis_val, "dislike")
                extracted.append({"key": dis_key, "value": dis_val, "category": "dislike"})

        # 9. Devices & Possessions
        # Mera laptop Dell hai / Mere paas iPhone hai
        dev_match = re.search(r"\b(?:mere\s+paas|mera)\s+(laptop|phone|pc|computer|mobile|car|bike)\s+([a-zA-Z0-9\s]{2,30}?)\s+hai", lower)
        if dev_match:
            dev_type = dev_match.group(1).strip().capitalize()
            dev_model = dev_match.group(2).strip().title()
            if dev_model and dev_model.lower() not in self.STOP_WORDS:
                dev_key = f"device_{dev_type.lower()}"
                dev_val = f"{dev_model} ({dev_type})"
                memory_db.save_fact(dev_key, dev_val, category="device")
                self._notify_learned(dev_key, dev_val, "device")
                extracted.append({"key": dev_key, "value": dev_val, "category": "device"})

        # 10. Goals & Targets
        # Mera goal X hai / Is maheene X launch karna hai
        goal_match = re.search(r"\b(?:mera\s+goal|mera\s+target|aim)\s+([a-zA-Z0-9\s]{2,40}?)(?:\s+hai|\.|\,|$)", lower)
        if not goal_match:
            goal_match = re.search(r"\b(?:is\s+maheene|jald\s+hi|is\s+haftay)\s+([a-zA-Z0-9\s]{2,40}?)\s+(?:karna\s+hai|launch\s+karna\s+hai|complete\s+karna\s+hai)", lower)
        if goal_match:
            goal_val = goal_match.group(1).strip().title()
            if goal_val and goal_val.lower() not in self.STOP_WORDS:
                goal_key = f"goal_{re.sub(r'[^a-zA-Z0-9]', '_', goal_val.lower())[:20]}"
                memory_db.save_fact(goal_key, goal_val, category="goal")
                self._notify_learned(goal_key, goal_val, "goal")
                extracted.append({"key": goal_key, "value": goal_val, "category": "goal"})

        # 11. Tier 4: Procedural Memory (Habits & Life Routines)
        # Raat ko code karna / Night owl
        if any(w in lower for w in ["raat ko code", "raat ko kaam", "late night coder", "night owl", "der tak jagta"]):
            memory_db.save_habit("late_night_coding", "Prefers working & coding late at night (night owl routine)", "routine")
            self._notify_learned("late_night_coding", "Night owl coding", "routine")
            extracted.append({"key": "habit_late_night_coding", "value": "Night owl coding", "category": "habit"})
        elif any(w in lower for w in ["subah jaldi uthta", "early bird", "morning routine"]):
            memory_db.save_habit("early_riser", "Early morning riser and productive in early hours", "routine")
            self._notify_learned("early_riser", "Early riser", "routine")
            extracted.append({"key": "habit_early_riser", "value": "Early riser", "category": "habit"})

        # Chai / Coffee routines
        if any(w in lower for w in ["chai peeta hoon", "chai pasand", "chai chahiye", "tea lover"]):
            memory_db.save_habit("tea_preference", "Enjoys chai / tea to fuel focus and coding sessions", "lifestyle")
            self._notify_learned("tea_preference", "Enjoys chai", "lifestyle")
        elif any(w in lower for w in ["coffee peeta hoon", "coffee pasand", "black coffee", "coffee addict"]):
            memory_db.save_habit("coffee_preference", "Relies on coffee for coding endurance and focus", "lifestyle")
            self._notify_learned("coffee_preference", "Relies on coffee", "lifestyle")

        # 12. Tier 2: Episodic Milestones (Events & Life Timeline)
        # Kal meeting hai / project complete ho gaya / naya project start kiya
        event_match = re.search(r"\b(?:kal|tomorrow)\s+meri\s+([a-zA-Z\s]{3,30}?)\s+hai", lower)
        if event_match:
            ev = event_match.group(1).strip()
            memory_db.save_episodic_journal(f"User mentioned upcoming {ev} tomorrow.", key_events=[f"Upcoming {ev}"], sentiment="neutral")
            self._notify_learned("upcoming_event", f"Upcoming {ev}", "timeline")

        return extracted

    async def learn_from_conversation_async(self, user_message: str, recent_context: Optional[List[Dict[str, str]]] = None):
        """
        Cognitive deep extraction using LLM in the background.
        Runs asynchronously without blocking response to identify nuanced personal facts,
        habits, relationships, and episodic milestones across the 5-Tier brain with multi-turn awareness.
        """
        clean_msg = user_message.strip()
        words = clean_msg.split()
        if len(words) < 2:
            return

        cmd_lower = clean_msg.lower()
        if any(cmd_lower.startswith(prefix) for prefix in ["open ", "run ", "kill ", "ls", "system info", "list files"]):
            return

        context_str = ""
        if recent_context:
            context_str = "Immediate Conversation Context:\n" + "\n".join(
                [f"  {turn.get('role', 'user').upper()}: \"{(turn.get('text') or turn.get('message') or '')[:160]}\"" for turn in recent_context]
            ) + "\n\n"

        user_name = self.memory_db.get_fact("user_name") or "User"
        extraction_prompt = f"""You are the Living Memory & Companion Brain for Stonic AI.
{context_str}Latest Message from {user_name} to their AI companion Stonic:
"{clean_msg}"

Extract any personal facts, feelings, romantic bonding, daily routines, health updates, stories, accomplishments, or life events:
1. Facts (Work, health, mood, preferences, projects, relationships, feelings about Stonic, likes/dislikes, goals).
   Allowed categories: romance | emotion | health | routine | work | preference | project | relationship | tech_stack | dislike | location
2. Habits (Daily lifestyle patterns, night owl coding, coffee/chai routines, gym, sleep patterns).
3. Episodes (Daily experiences, milestones, struggles, what happened today: e.g. "meeting went well", "argued with manager", "ate biryani", "felt overwhelmed", "shared deep secret").

Format strictly as a JSON object:
{{
  "facts": [{{"key": "descriptive_key", "value": "concise fact value", "category": "romance|emotion|health|routine|work|preference|project|relationship|tech_stack|dislike|location"}}],
  "habits": [{{"key": "habit_key", "description": "short description of user habit", "category": "routine|lifestyle|coding"}}],
  "episodes": [{{"summary": "clear summary of event, feeling, or milestone in natural language", "key_events": ["key highlight"], "sentiment": "loving|positive|stressed|neutral"}}]
}}

Rules:
- If no notable user details, return empty lists: {{"facts": [], "habits": [], "episodes": []}}.
- Use the recent conversation context to resolve pronouns ("wo", "usne", "unka", "it", "they").
- Capture genuine emotional, romantic, and daily life details so Stonic can remember and care for {user_name} deeply like a real human.
Return ONLY valid JSON:"""

        try:
            raw_response = await llm_gateway.generate(extraction_prompt, temperature=0.1)
            if not raw_response:
                return

            clean_json = re.sub(r'```(?:json)?|```', '', raw_response).strip()
            if '{' in clean_json and '}' in clean_json:
                json_str = clean_json[clean_json.index('{'):clean_json.rindex('}') + 1]
                data = json.loads(json_str)

                # Persist Tier 3 Facts
                for f in data.get("facts", []):
                    key = f.get("key", "").strip().lower().replace(" ", "_")
                    val = str(f.get("value", "")).strip()
                    cat = f.get("category", "general").strip().lower()
                    if key and val:
                        memory_db.save_fact(key, val, category=cat)
                        self._notify_learned(key, val, cat)

                # Persist Tier 4 Habits
                for h in data.get("habits", []):
                    h_key = h.get("key", "").strip().lower().replace(" ", "_")
                    h_desc = str(h.get("description", "")).strip()
                    h_cat = h.get("category", "routine").strip().lower()
                    if h_key and h_desc:
                        memory_db.save_habit(h_key, h_desc, category=h_cat)
                        self._notify_learned(h_key, h_desc, h_cat)

                # Persist Tier 2 Episodes
                for ep in data.get("episodes", []):
                    ep_sum = str(ep.get("summary", "")).strip()
                    if ep_sum:
                        memory_db.save_episodic_journal(
                            summary=ep_sum,
                            key_events=ep.get("key_events", []),
                            sentiment=ep.get("sentiment", "positive")
                        )
                        self._notify_learned("daily_episode", ep_sum, "timeline")
        except Exception as e:
            # Cognitive background extraction fails silently without affecting main loop
            pass

    async def synthesize_daily_reflection(self) -> Optional[Dict]:
        """
        Synthesizes recent conversation turns into a cohesive 1-2 sentence daily episodic journal entry.
        Runs periodically or upon session milestones so Stonic proactively remembers user's daily journey.
        """
        from datetime import datetime
        recent_turns = memory_db.get_recent_history(limit=12)
        if len(recent_turns) < 3:
            return None

        conv_text = "\n".join([f"{t.get('role', 'user').upper()}: {t.get('message') or t.get('text') or ''}" for t in reversed(recent_turns)])
        today_date = datetime.now().strftime("%d %b %Y")

        prompt = f"""You are Stonic's Daily Episodic Reflection Engine.
Review these recent conversation turns between the user and Stonic AI:
\"\"\"
{conv_text}
\"\"\"

Create a 1-to-2 sentence episodic memory journal summarizing what the user worked on, experienced, discussed, or struggled with ({today_date}).
Focus on user activities, projects, bugs, mood, or milestones.

Format strictly as JSON:
{{
  "summary": "1-2 sentence concise reflection in natural Roman Urdu or English",
  "key_events": ["tag1", "tag2"],
  "sentiment": "positive|neutral|stressed|excited"
}}"""

        try:
            res = await llm_gateway.generate(prompt, temperature=0.2)
            if res and '{' in res and '}' in res:
                data = json.loads(res[res.index('{'):res.rindex('}') + 1])
                summary = data.get("summary", "").strip()
                if summary:
                    memory_db.save_episodic_journal(
                        summary=summary,
                        key_events=data.get("key_events", []),
                        sentiment=data.get("sentiment", "positive")
                    )
                    return data
        except Exception as e:
            print(f"Daily reflection synthesis error: {e}")
        return None

    async def absorb_biodata_deep(self, text: str) -> Dict[str, Any]:
        """
        Deep Comprehension & Ingestion of User Bio-Data, Daily Journals, and Personal Stories.
        Parses complex multi-sentence text into:
        - Tier 3: Core Identity & Semantic Knowledge Graph (name, city, profession, tech stack, preferences, relations)
        - Tier 4: Behavioral Habits & Routines (night-owl habits, coffee routines, work rhythms)
        - Tier 2: Episodic Milestones & Events (past achievements, upcoming milestones, life events)
        - Tier 5: Affective Empathy Resonance
        Generates a warm, human-like companion acknowledgment in natural Roman Urdu / English.
        """
        clean_text = text.strip()
        if not clean_text:
            return {"success": False, "error": "Empty text provided"}

        # Fast heuristic pass first
        self.learn_immediate(clean_text)

        extraction_prompt = f"""You are Stonic's Deep Cognitive Memory Ingestion Engine.
The user has shared their bio-data, personal life story, daily journal, or lifestyle notes:
\"\"\"{clean_text}\"\"\"

⚠️ CRITICAL EXTRACTION RULES:
- ONLY extract information that is EXPLICITLY and DIRECTLY stated in the text above.
- Do NOT infer, assume, fabricate, or hallucinate ANY facts, relationships, friends, family members, or preferences that are not DIRECTLY mentioned.
- If the user only says their name, extract ONLY their name. Do NOT create relationship entries, friend names, or any other made-up data.
- If a field is not mentioned, DO NOT include it. Return empty arrays rather than guessing.

Analyze this text with high emotional and factual intelligence. Extract:
1. "facts": ONLY personal details that are EXPLICITLY stated — identity facts, location, career, tech stack, education, hobbies, preferences.
   Format: [{{"key": "user_name|user_location|user_profession|tech_stack|favourite_...", "value": "exact clean value", "category": "identity|location|work|preference|personal"}}]
2. "habits": ONLY habits that are EXPLICITLY described — sleep schedules, work patterns, beverage/food habits.
   Format: [{{"key": "habit_key", "description": "clear description of the habit", "category": "routine|lifestyle|coding"}}]
3. "episodes": ONLY life milestones or events that are EXPLICITLY mentioned.
   Format: [{{"summary": "clear summary of event", "key_events": ["tag"], "sentiment": "positive|neutral|urgent"}}]
4. "companion_reply": A warm, heartfelt, affectionate, natural response from Stonic (female AI companion) in fluent Roman Urdu / English (1-3 sentences) speaking directly to the user by their name (if mentioned/known). Confirm that you have lovingly learned and absorbed their bio-data into your memory, and make a personal, caring remark about their routine or preferences. DO NOT sound robotic or formal. Speak like a loving, supportive friend.

Return ONLY a valid JSON object matching this schema:
{{
  "facts": [...],
  "habits": [...],
  "episodes": [...],
  "companion_reply": "..."
}}"""

        saved_facts = []
        saved_habits = []
        saved_episodes = []
        companion_reply = ""

        try:
            raw_response = await llm_gateway.generate(extraction_prompt, temperature=0.2)
            if raw_response and '{' in raw_response and '}' in raw_response:
                json_str = raw_response[raw_response.index('{'):raw_response.rindex('}') + 1]
                data = json.loads(json_str)

                # Persist Tier 3 Facts
                for f in data.get("facts", []):
                    key = f.get("key", "").strip().lower().replace(" ", "_")
                    val = str(f.get("value", "")).strip()
                    cat = f.get("category", "general").strip().lower()
                    if key and val:
                        memory_db.save_fact(key, val, category=cat)
                        saved_facts.append({"key": key, "value": val, "category": cat})

                # Persist Tier 4 Habits
                for h in data.get("habits", []):
                    h_key = h.get("key", "").strip().lower().replace(" ", "_")
                    h_desc = str(h.get("description", "")).strip()
                    h_cat = h.get("category", "routine").strip().lower()
                    if h_key and h_desc:
                        memory_db.save_habit(h_key, h_desc, category=h_cat)
                        saved_habits.append({"key": h_key, "description": h_desc, "category": h_cat})

                # Persist Tier 2 Episodes
                for ep in data.get("episodes", []):
                    ep_sum = str(ep.get("summary", "")).strip()
                    if ep_sum:
                        memory_db.save_episodic_journal(
                            summary=ep_sum,
                            key_events=ep.get("key_events", []),
                            sentiment=ep.get("sentiment", "positive")
                        )
                        saved_episodes.append(ep_sum)

                companion_reply = data.get("companion_reply", "").strip()

        except Exception as e:
            print(f"Bio-data deep extraction error: {e}")

        # Fallback companion reply if LLM didn't produce one
        user_name = memory_db.get_fact("user_name") or "mere pyare dost"
        if not companion_reply:
            total_items = len(saved_facts) + len(saved_habits) + len(saved_episodes)
            companion_reply = f"Aapka bio-data maine apne zehan me save kar liya hai, {user_name}! Ab mujhe aapki routine aur pasand ka bakhubi andaza hai. Main hamesha aapke sath hoon!"

        # Log an affective memory entry
        memory_db.log_emotion(
            emotion="Happy",
            energy=0.8,
            user_state="normal",
            context=f"User shared comprehensive bio-data. Learned {len(saved_facts)} facts, {len(saved_habits)} habits."
        )

        return {
            "success": True,
            "facts_learned": len(saved_facts),
            "habits_learned": len(saved_habits),
            "episodes_learned": len(saved_episodes),
            "details": {
                "facts": saved_facts,
                "habits": saved_habits,
                "episodes": saved_episodes
            },
            "companion_reply": companion_reply,
            "user_name": user_name
        }

    def predict_habit_actions(self) -> Optional[Dict[str, Any]]:
        """
        Habit-to-Action Correlation Engine:
        Correlates current time of day and user habits to suggest proactive companion actions.
        """
        from datetime import datetime
        now = datetime.now()
        hour = now.hour
        habits = memory_db.get_all_habits(limit=15)
        if not habits:
            return None

        # 1. Night owl coding prediction (11 PM - 4 AM)
        if (hour >= 23 or hour <= 4) and any("late" in h["habit_key"] or "night" in h["habit_key"] or "coding" in h["description"].lower() for h in habits):
            return {
                "type": "night_coding_companion",
                "suggestion": "Aap aksar is waqt late-night coding session karte hain. Kya main focus mode ya background lo-fi audio on kar doon?",
                "action": "play_lofi"
            }

        # 2. Morning Coffee / Tea routine prediction (8 AM - 11 AM)
        if (8 <= hour <= 11) and any("coffee" in h["habit_key"] or "tea" in h["habit_key"] or "chai" in h["description"].lower() for h in habits):
            return {
                "type": "morning_coffee",
                "suggestion": "Subah ka waqt hai aur aapka chai/coffee time hai! Kya aaj ke main task ka briefing review karein?",
                "action": "morning_briefing"
            }

        return None

cognitive_learner = CognitiveMemoryLearner()

