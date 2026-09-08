#!/usr/bin/env python3
"""
scripts/ingest_master_profile.py
================================
Ingests user's personal profile into Stonic AI's 5-Tier Memory Brain.

INSTRUCTIONS:
1. Copy data/user_profile_template.md to data/user_profile_master.md
2. Fill in YOUR personal details in user_profile_master.md
3. Run this script: python scripts/ingest_master_profile.py
4. Your data will be loaded into Stonic's memory system
"""

import sys
import os
import time
import json
from pathlib import Path

# Ensure project root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.memory_db import memory_db

PROFILE_PATH = Path(__file__).parent.parent / "data" / "user_profile_master.md"
TEMPLATE_PATH = Path(__file__).parent.parent / "data" / "user_profile_template.md"
CUSTOM_FACTS_PATH = Path(__file__).parent.parent / "data" / "custom_facts.json"


def load_custom_facts():
    """Load user-defined facts from custom_facts.json if it exists."""
    if CUSTOM_FACTS_PATH.exists():
        with open(CUSTOM_FACTS_PATH, "r") as f:
            return json.load(f)
    return {}


def ingest_master_profile():
    print("=" * 70)
    print("🚀 Ingesting Your Personal Profile into 5-Tier Memory Brain")
    print("=" * 70)

    # Check if profile exists
    if not PROFILE_PATH.exists():
        print("\n⚠️  No personal profile found!")
        print(f"📋 Please copy the template:")
        print(f"   cp {TEMPLATE_PATH} {PROFILE_PATH}")
        print(f"   nano {PROFILE_PATH}")
        print(f"\n   Then fill in YOUR details and run this script again.")
        return False

    # Load custom facts if available
    custom_facts = load_custom_facts()

    # ---------------------------------------------------------
    # TIER 3: CORE PERSONAL & IDENTITY FACTS (is_core = True)
    # ---------------------------------------------------------
    print("\n📝 Loading core identity facts...")

    # Default identity facts - user should customize these
    core_facts = [
        ("user_name", "YOUR_NAME", "identity"),
        ("full_name", "YOUR_FULL_NAME", "identity"),
        ("dob", "YOUR_DATE_OF_BIRTH", "identity"),
        ("age", "YOUR_AGE", "identity"),
        ("hometown", "YOUR_HOMETOWN", "location"),
        ("current_city", "YOUR_CURRENT_CITY", "location"),
        ("profession", "YOUR_PROFESSION", "work"),
        ("company", "YOUR_COMPANY", "work"),
        ("tech_skills", "YOUR_TECH_SKILLS", "tech_stack"),
        ("core_personality", "YOUR_PERSONALITY", "personal"),
    ]

    # Override with custom facts if provided
    if custom_facts:
        for i, (key, val, cat) in enumerate(core_facts):
            if key in custom_facts:
                core_facts[i] = (key, custom_facts[key], cat)

    for key, val, cat in core_facts:
        memory_db.save_fact(key, val, category=cat, is_core=True)
        print(f"  [FACT] {key}: {val[:50]}...")

    # ---------------------------------------------------------
    # TIER 3: RELATIONSHIPS & SOCIAL GRAPH (is_core = True)
    # ---------------------------------------------------------
    print("\n💕 Loading relationships...")

    relationships = [
        ("relation_partner", "YOUR_PARTNER_NAME — YOUR_PARTNER_DESCRIPTION", "relationship"),
        ("relation_father", "YOUR_FATHER_NAME — YOUR_FATHER_DESCRIPTION", "relationship"),
        ("relation_mother", "YOUR_MOTHER_NAME — YOUR_MOTHER_DESCRIPTION", "relationship"),
        ("relation_brother", "YOUR_BROTHER_NAME — YOUR_BROTHER_DESCRIPTION", "relationship"),
        ("relation_sister", "YOUR_SISTER_NAME — YOUR_SISTER_DESCRIPTION", "relationship"),
        ("relation_best_friend", "YOUR_BEST_FRIEND_NAME — YOUR_BEST_FRIEND_DESCRIPTION", "relationship"),
    ]

    # Override with custom facts if provided
    if custom_facts:
        for i, (key, val, cat) in enumerate(relationships):
            if key in custom_facts:
                relationships[i] = (key, custom_facts[key], cat)

    for key, val, cat in relationships:
        memory_db.save_fact(key, val, category=cat, is_core=True)
        print(f"  [RELATION] {key}: {val[:50]}...")

    # ---------------------------------------------------------
    # TIER 2: EPISODIC JOURNALS & TIMELINE MILESTONES
    # ---------------------------------------------------------
    print("\n📅 Loading life events...")

    episodes = [
        ("Your birth story", "YOUR_BIRTH_DATE", ["birth"], "positive"),
        ("Your education milestones", "YOUR_EDUCATION_DATE", ["education"], "positive"),
        ("Your career milestones", "YOUR_CAREER_DATE", ["career"], "positive"),
        ("Important relationships", "YOUR_RELATIONSHIP_DATE", ["relationship"], "positive"),
    ]

    # Override with custom facts if provided
    if custom_facts and "episodes" in custom_facts:
        episodes = custom_facts["episodes"]

    for summary, date_str, tags, sentiment in episodes:
        memory_db.save_episodic_journal(summary=summary, date_str=date_str, key_events=tags, sentiment=sentiment)
        print(f"  [EPISODE] {date_str}: {summary[:50]}...")

    # ---------------------------------------------------------
    # TIER 4: PROCEDURAL HABITS & WORKFLOWS
    # ---------------------------------------------------------
    print("\n🔄 Loading habits...")

    habits = [
        ("daily_routine", "YOUR_DAILY_ROUTINE_DESCRIPTION", "lifestyle"),
        ("work_habits", "YOUR_WORK_HABITS_DESCRIPTION", "routine"),
        ("hobbies", "YOUR_HOBBIES_DESCRIPTION", "lifestyle"),
    ]

    # Override with custom facts if provided
    if custom_facts and "habits" in custom_facts:
        habits = custom_facts["habits"]

    for h_key, desc, cat in habits:
        memory_db.save_habit(h_key, desc, category=cat)
        print(f"  [HABIT] {h_key}: {desc[:50]}...")

    print("\n" + "=" * 70)
    print("✅ Profile ingestion complete!")
    print("=" * 70)
    print("\nStonic now knows about you! Start chatting to build your relationship.")

    return True


if __name__ == "__main__":
    ingest_master_profile()
