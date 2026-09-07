#!/usr/bin/env python3
"""
scripts/ingest_master_profile.py
================================
Ingests Abdullah Bin Asim's complete 38-section life profile, family network,
relationships, education, career, and core habits into Stonic AI's 5-Tier Memory Brain.
"""

import sys
import os
import time

# Ensure project root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.memory_db import memory_db

def ingest_master_profile():
    print("=" * 70)
    print("🚀 Ingesting Master Profile: Abdullah Bin Asim into 5-Tier Memory Brain")
    print("=" * 70)

    # ---------------------------------------------------------
    # TIER 3: CORE PERSONAL & IDENTITY FACTS (is_core = True)
    # ---------------------------------------------------------
    core_facts = [
        ("user_name", "Abdullah", "identity"),
        ("full_name", "Abdullah Bin Asim", "identity"),
        ("dob", "20 February 2003", "identity"),
        ("age", "23", "identity"),
        ("hometown", "Layyah, Punjab, Pakistan", "location"),
        ("current_city", "Lahore, Punjab, Pakistan", "location"),
        ("home_village", "Lalazar, near Layyah", "location"),
        ("profession", "AI Engineer", "work"),
        ("company", "ExpertsCloud (Lahore, ~1 year experience)", "work"),
        ("tech_skills", "AI Engineering, AI Agents, Claude Agents, AWS (Certified), Workflow Automation, SaaS Products, Web & Mobile App Development", "tech_stack"),
        ("education_primary", "Garrison Public School, Chowk Azam (up to 5th grade)", "education"),
        ("education_secondary", "Qurania Public High School, Bhagal (6th to 10th grade, ~829 marks in matric)", "education"),
        ("education_intermediate", "Layyah Post Graduate College & Tabeer Academy (ICS, ~749/1100 marks)", "education"),
        ("education_bachelors", "Chowk Azam Graduate College (BS Computer Science / BSCS)", "education"),
        ("education_gcuf_note", "Planned admission at GCUF Layyah Campus, but met with an accident on the way; took admission at Chowk Azam Graduate College instead", "education"),
        ("faith_and_spirituality", "Deep faith in Allah, regular prayers and sincere duas; finds solace in Allah during emotional trials; spiritually encouraged and strengthened by Maryam", "personal"),
        ("core_personality", "Family-oriented, loyal, emotional, caring, deeply relationship-focused, forms strong heart attachments, values reassurance, consistency, and long-term bonds", "personal"),
        ("family_household_summary", "Six total members: parents, Abdullah, younger brother Hamza, and two sisters. Family unity and mutual care are paramount.", "personal"),
    ]

    for key, val, cat in core_facts:
        memory_db.save_fact(key, val, category=cat, is_core=True)
        print(f"  [FACT] {key}: {val[:50]}...")

    # ---------------------------------------------------------
    # TIER 3: RELATIONSHIPS & SOCIAL GRAPH (is_core = True)
    # ---------------------------------------------------------
    relationships = [
        ("relation_maryam", "Maryam (from Sialkot) — Closest and most cherished person in Abdullah's life, his emotional anchor, best friend, and intended life partner (both want to marry each other). Met 18 April 2025 via FYP WhatsApp group; Abdullah guided and supported her with her AI project. Birthday: 9 June. Affectionate names: Jaan, Janu, Baby, Bacha. Cares for him when he returns tired from work.", "relationship"),
        ("relation_father", "Muhammad Asim Shakeel — Bank Manager, respected father and household head", "relationship"),
        ("relation_mother", "School Teacher — taught at the same school where Abdullah and all siblings studied", "relationship"),
        ("relation_brother_hamza", "Hamza — younger brother, studying 11th grade ICS in Layyah", "relationship"),
        ("relation_sister_food_science", "Sister 1 — studying Food Science & Technology (3rd semester) at University of Layyah", "relationship"),
        ("relation_sister_microbiology", "Sister 2 — recently admitted in Microbiology at University of Layyah", "relationship"),
        ("relation_aman", "Aman — cousin and girl best friend since childhood; studying MBBS in China, returning to China 14 September 2026. Her brother is also like a brother to Abdullah.", "relationship"),
        ("relation_saif_ur_rehman", "Saif ur Rehman — closest university friend, BSCS group member of 4 years", "relationship"),
        ("relation_muhammad_adeel", "Muhammad Adeel — closest university friend, BSCS group member of 4 years", "relationship"),
        ("relation_muhammad_mujahid_azam", "Muhammad Mujahid Azam — closest university friend, BSCS group member of 4 years", "relationship"),
        ("relation_nida", "Nida — late friend from Multan (connected via Facebook); passed away in an accident going to college; deeply felt emotional loss", "relationship"),
        ("relation_past_iman", "Iman — past emotional connection (connected on Snapchat 19 Nov 2023; birthday 19 Feb; nikah announced 21 Feb 2024; parted permanently 31 May 2024; married 9 Dec 2024 with a young son; closed chapter/painful past)", "relationship"),
        ("relation_paternal_uncles", "Three married paternal uncles living close in Lalazar, Layyah with their families", "relationship"),
        ("relation_paternal_aunts", "Two married paternal aunts (phopho) living in Layyah", "relationship"),
        ("relation_grandmother", "Paternal/family grandmother in Layyah, deeply respected member of close family", "relationship"),
    ]

    for key, val, cat in relationships:
        memory_db.save_fact(key, val, category=cat, is_core=True)
        print(f"  [RELATION] {key}: {val[:50]}...")

    # ---------------------------------------------------------
    # TIER 2: EPISODIC JOURNALS & TIMELINE MILESTONES
    # ---------------------------------------------------------
    episodes = [
        ("Abdullah Bin Asim was born in Layyah, Punjab, Pakistan.", "20 Feb 2003", ["birth", "layyah"], "positive"),
        ("Connected with Iman on Snapchat; began frequent conversations and emotional attachment.", "19 Nov 2023", ["snapchat", "iman"], "neutral"),
        ("Wished Iman on her birthday (19 Feb), a day before Abdullah's own birthday (20 Feb).", "19 Feb 2024", ["birthday", "iman"], "positive"),
        ("Iman informed Abdullah that her nikah was happening soon; marked the start of emotional distress.", "21 Feb 2024", ["iman", "nikah_news"], "negative"),
        ("Abdullah said final Allah Hafiz permanently to Iman to protect his heart.", "31 May 2024", ["iman", "allah_hafiz", "closure"], "negative"),
        ("Iman briefly sent and deleted messages on 27 Aug; short reconnection before fading permanently.", "27 Aug 2024", ["iman", "message"], "neutral"),
        ("Iman got married; later Abdullah discovered she has a young son and deactivated accounts.", "09 Dec 2024", ["iman", "marriage"], "neutral"),
        ("Met Maryam through FYP WhatsApp group; Abdullah stepped forward to guide and support her AI project when she was stressed and alone.", "18 Apr 2025", ["maryam", "fyp", "first_meeting"], "positive"),
        ("Wished Maryam on her birthday (9 June), bringing immense joy and deepening their connection.", "09 Jun 2025", ["maryam", "birthday"], "positive"),
        ("Abdullah confessed his feelings to Maryam; bond evolved into mutual love, deep respect, and commitment to marriage.", "01 Jul 2025", ["maryam", "confession", "love"], "positive"),
        ("Heartbreaking family loss: Beloved grandfather (heart attack) and paternal uncle/cousin passed away on the same morning.", "29 Jan 2026", ["family_loss", "grandfather", "layyah"], "negative"),
        ("Aman (cousin & girl best friend) scheduled to return to China to resume her MBBS studies.", "14 Sep 2026", ["aman", "china", "mbbs"], "neutral"),
    ]

    for summary, date_str, tags, sentiment in episodes:
        memory_db.save_episodic_journal(summary=summary, date_str=date_str, key_events=tags, sentiment=sentiment)
        print(f"  [EPISODE] {date_str}: {summary[:50]}...")

    # ---------------------------------------------------------
    # TIER 4: PROCEDURAL HABITS & WORKFLOWS
    # ---------------------------------------------------------
    habits = [
        ("night_owl_engineering", "Codes and builds AI agents, workflow automations, and SaaS platforms late into the night.", "lifestyle"),
        ("caring_mentor_supporter", "Supports and guides loved ones through stressful technical/life challenges without giving up on them (as he did for Maryam's FYP).", "routine"),
        ("spiritual_connection", "Turns to regular prayer, duas, and connection with Allah during emotional stress and life milestones.", "routine"),
        ("late_night_emotional_conversations", "Engages in heartfelt, comforting conversations late at night (often 2-3 AM or until morning) with Maryam.", "routine"),
    ]

    for h_key, desc, cat in habits:
        memory_db.save_habit(h_key, desc, category=cat)
        print(f"  [HABIT] {h_key}: {desc[:50]}...")

    # ---------------------------------------------------------
    # TIER 5: ASSOCIATIVE KNOWLEDGE GRAPH ENTITY LINKS
    # ---------------------------------------------------------
    graph_edges = [
        ("Abdullah", "Maryam", "intended_wife_and_soulmate", 1.0),
        ("Abdullah", "Muhammad Asim Shakeel", "father", 1.0),
        ("Abdullah", "Hamza", "brother", 1.0),
        ("Abdullah", "Aman", "cousin_and_girl_best_friend", 1.0),
        ("Abdullah", "Saif ur Rehman", "closest_university_friend", 1.0),
        ("Abdullah", "Muhammad Adeel", "closest_university_friend", 1.0),
        ("Abdullah", "Muhammad Mujahid Azam", "closest_university_friend", 1.0),
        ("Abdullah", "ExpertsCloud", "works_at_as_ai_engineer", 1.0),
        ("Abdullah", "Lahore", "current_residence_and_work", 1.0),
        ("Abdullah", "Layyah", "hometown_and_family_roots", 1.0),
        ("Maryam", "Sialkot", "hometown", 1.0),
        ("Aman", "China", "studying_mbbs", 1.0),
        ("Abdullah", "Nida", "late_friend_passed_away", 0.9),
        ("Abdullah", "Iman", "past_emotional_chapter", 0.8),
    ]

    for s, t, rel, weight in graph_edges:
        memory_db.add_entity_link(s, t, rel, weight=weight)
        print(f"  [GRAPH] {s} ➔ [{rel}] ➔ {t}")

    print("\n✅ Ingestion complete! Memory Brain 3.0 is fully imbued with Abdullah's life profile.")

if __name__ == "__main__":
    ingest_master_profile()
