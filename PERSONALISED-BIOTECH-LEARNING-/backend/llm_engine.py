# ─────────────────────────────────────
# backend/llm_engine.py
# Google Gemini API — core AI functions
# ─────────────────────────────────────

import google.generativeai as genai
from dotenv import load_dotenv
import os
import json
import re

from utils.prompts import (
    lesson_prompt,
    summary_prompt,
    chat_prompt,
    quiz_prompt,
    recommendation_prompt,
)

load_dotenv()

# ── Configure Gemini ──
genai.configure(api_key=os.getenv("AIzaSyAKwJV-2VRlefAlDB33sk8p54aa6NzgJJQ"))
model = genai.GenerativeModel("gemini-1.5-flash")


def _call_gemini(prompt: str) -> str:
    """Raw Gemini call — returns text response."""
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        raise RuntimeError(f"Gemini API error: {str(e)}")


def _extract_json(text: str) -> dict:
    """Safely extract JSON from Gemini response."""
    try:
        # Remove markdown code fences if present
        clean = re.sub(r"```json|```", "", text).strip()
        return json.loads(clean)
    except json.JSONDecodeError:
        raise ValueError(f"Could not parse JSON from Gemini response:\n{text}")


# ──────────────────────────────────────────
# 1. GENERATE LESSON
# ──────────────────────────────────────────
def generate_lesson(topic: str, level: str = "intermediate") -> str:
    """
    Returns a full markdown-formatted lesson on the given topic.
    """
    prompt = lesson_prompt(topic, level)
    return _call_gemini(prompt)


# ──────────────────────────────────────────
# 2. SUMMARIZE TOPIC
# ──────────────────────────────────────────
def summarize_topic(topic: str, level: str = "intermediate") -> str:
    """
    Returns a short 3-4 sentence summary of the topic.
    """
    prompt = summary_prompt(topic, level)
    return _call_gemini(prompt)


# ──────────────────────────────────────────
# 3. CHAT WITH AI TUTOR
# ──────────────────────────────────────────
def chat_with_tutor(
    user_message: str,
    level: str = "intermediate",
    history: list = []
) -> dict:
    """
    Handles chatbot conversation.
    Returns { "reply": str, "pathway": list | None }
    """
    prompt   = chat_prompt(user_message, level, history)
    raw_text = _call_gemini(prompt)

    # Check if Gemini returned a pathway
    pathway = None
    if "PATHWAY:" in raw_text:
        try:
            path_line = [l for l in raw_text.split("\n") if "PATHWAY:" in l][0]
            path_str  = path_line.replace("PATHWAY:", "").strip()
            # Parse [topic1, topic2, ...] format
            pathway = [t.strip().strip("[]'\"") for t in path_str.split(",")]
            # Clean reply text (remove the PATHWAY line)
            reply = "\n".join([l for l in raw_text.split("\n") if "PATHWAY:" not in l]).strip()
        except Exception:
            reply = raw_text
    else:
        reply = raw_text

    return {"reply": reply, "pathway": pathway}


# ──────────────────────────────────────────
# 4. GENERATE QUIZ QUESTIONS
# ──────────────────────────────────────────
def generate_quiz(
    topic: str,
    level: str = "intermediate",
    num_questions: int = 5
) -> list:
    """
    Returns a list of MCQ dicts:
    [{ question, options, correct_index, explanation }]
    """
    prompt   = quiz_prompt(topic, level, num_questions)
    raw_text = _call_gemini(prompt)
    data     = _extract_json(raw_text)
    return data.get("questions", [])


# ──────────────────────────────────────────
# 5. GET RECOMMENDATIONS
# ──────────────────────────────────────────
def get_recommendations(scores: list, level: str = "intermediate") -> list:
    """
    scores = [{ topic, percentage }, ...]
    Returns [{ topic, priority, reason }, ...]
    """
    prompt   = recommendation_prompt(scores, level)
    raw_text = _call_gemini(prompt)
    data     = _extract_json(raw_text)
    return data.get("recommendations", [])