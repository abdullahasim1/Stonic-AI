import re
import json
import asyncio
from typing import Dict, List, Optional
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
        pass

    def learn_immediate(self, text: str) -> List[Dict[str, str]]:
        """
        Fast zero-latency heuristic extraction running synchronously before LLM response.
        Captures high-frequency identity, city, work, and preferences instantly.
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
                extracted.append({"key": "user_name", "value": name_val, "category": "identity"})

        # 2. Location / City / Country
        # Main X me rehta hoon / I live in X / I am from X / Mera shehar X hai
        loc_match = re.search(r"\bmain\s+([a-zA-Z\s]{2,25}?)\s+(?:me|mein)\s+rehta\s+hoon", lower)
        if not loc_match:
            loc_match = re.search(r"\bi live in\s+([a-zA-Z\s]{2,25}?)(?:\.|\,|$)", lower)
        if not loc_match:
            loc_match = re.search(r"\bi am from\s+([a-zA-Z\s]{2,25}?)(?:\.|\,|$)", lower)
        if not loc_match:
            loc_match = re.search(r"\bmera shehar\s+([a-zA-Z\s]{2,25}?)(?:\s+hai|\.|\,|$)", lower)
        if not loc_match:
            loc_match = re.search(r"\b(?:from|shehar)\s+([a-zA-Z\s]{2,25}?)(?:\s+hai|\.|\,|$)", lower)

        if loc_match:
            loc_val = loc_match.group(1).strip()
            if loc_val and loc_val not in self.STOP_WORDS:
                loc_title = loc_val.title()
                memory_db.save_fact("user_location", loc_title, category="location")
                extracted.append({"key": "user_location", "value": loc_title, "category": "location"})

        # 3. Profession / Work
        # Main [profession] hoon / I am a [profession] / Mera kaam [X] hai
        for prof in self.PROFESSIONS:
            if prof in lower:
                memory_db.save_fact("user_profession", prof.title(), category="work")
                extracted.append({"key": "user_profession", "value": prof.title(), "category": "work"})
                break

        work_match = re.search(r"\bi work as (?:a |an )?([a-zA-Z\s]{2,30}?)(?:\.|\,|$)", lower)
        if not work_match:
            work_match = re.search(r"\bmera (?:kaam|profession|job)\s+([a-zA-Z\s]{2,30}?)(?:\s+hai|\.|\,|$)", lower)
        if work_match:
            work_val = work_match.group(1).strip().title()
            memory_db.save_fact("user_profession", work_val, category="work")
            extracted.append({"key": "user_profession", "value": work_val, "category": "work"})

        # 4. Likes & Favourites
        # Mujhe X pasand hai / My favourite X is Y / Meri favourite X Y hai
        fav_match = re.search(r"\bmy fav(?:ourite)?\s+([a-zA-Z\s]{2,20}?)\s+is\s+([a-zA-Z0-9\s]{2,30}?)(?:\.|\,|$)", lower)
        if fav_match:
            item = fav_match.group(1).strip().lower().replace(" ", "_")
            val = fav_match.group(2).strip().title()
            key = f"favourite_{item}"
            memory_db.save_fact(key, val, category="preference")
            extracted.append({"key": key, "value": val, "category": "preference"})
        else:
            like_match = re.search(r"\bmujhe\s+([a-zA-Z0-9\s]{2,30}?)\s+pasand\s+hai", lower)
            if like_match:
                like_val = like_match.group(1).strip().title()
                key = f"likes_{re.sub(r'[^a-zA-Z0-9]', '_', like_val.lower())[:20]}"
                memory_db.save_fact(key, like_val, category="preference")
                extracted.append({"key": key, "value": like_val, "category": "preference"})

        # 5. Current Project
        # Mera project X hai / I am working on X / Main X bana raha hoon
        proj_match = re.search(r"\bmera project\s+([a-zA-Z0-9\s]{2,30}?)(?:\s+hai|\.|\,|$)", lower)
        if not proj_match:
            proj_match = re.search(r"\bi am working on\s+([a-zA-Z0-9\s]{2,30}?)(?:\.|\,|$)", lower)
        if not proj_match:
            proj_match = re.search(r"\bmain\s+([a-zA-Z0-9\s]{2,30}?)\s+bana\s+raha\s+hoon", lower)
        if proj_match:
            proj_val = proj_match.group(1).strip().title()
            memory_db.save_fact("current_project", proj_val, category="project")
            extracted.append({"key": "current_project", "value": proj_val, "category": "project"})

        return extracted

    async def learn_from_conversation_async(self, user_message: str):
        """
        Cognitive deep extraction using LLM in the background.
        Runs asynchronously without blocking response to identify nuanced personal facts.
        """
        clean_msg = user_message.strip()
        words = clean_msg.split()
        # Skip very short queries or system-like commands
        if len(words) < 3:
            return

        cmd_lower = clean_msg.lower()
        # Skip pure terminal tool commands
        if any(cmd_lower.startswith(prefix) for prefix in ["open ", "run ", "kill ", "ls", "system info", "list files"]):
            return

        extraction_prompt = f"""You are a precise Cognitive Memory Extractor for an AI Companion.
Analyze this message from the user:
"{clean_msg}"

Extract any personal facts the user explicitly reveals about THEMSELVES:
- Identity (name, nickname)
- Location (city, country, where they live)
- Work/Profession (job, occupation, skills, study, company)
- Preferences (favourite foods, music, games, hobbies, likes, dislikes)
- Habits & Lifestyle (daily routines, work hours, sleep habits)
- Current Projects (apps, coding projects, businesses they are building)

Rules:
1. ONLY extract permanent or semi-permanent facts about the user. Do NOT extract momentary feelings (e.g. "I am hungry").
2. Format as a valid JSON array of objects:
   [{{"key": "unique_descriptive_key", "value": "concise fact value", "category": "identity|work|location|preference|habit|project"}}]
3. If no personal facts about the user are stated, return [].
Return ONLY the JSON array:"""

        try:
            raw_response = await llm_gateway.generate(extraction_prompt, temperature=0.1)
            if not raw_response:
                return

            if '[' in raw_response and ']' in raw_response:
                json_str = raw_response[raw_response.index('['):raw_response.rindex(']') + 1]
                facts = json.loads(json_str)
                if isinstance(facts, list):
                    for f in facts:
                        key = f.get("key", "").strip().lower().replace(" ", "_")
                        val = str(f.get("value", "")).strip()
                        cat = f.get("category", "general").strip().lower()
                        if key and val:
                            memory_db.save_fact(key, val, category=cat)
        except Exception as e:
            # Cognitive background extraction fails silently without affecting main loop
            pass

cognitive_learner = CognitiveMemoryLearner()

