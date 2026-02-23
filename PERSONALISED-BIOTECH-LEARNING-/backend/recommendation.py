# ─────────────────────────────────────
# backend/recommendation.py
# Adaptive learning path logic
# ─────────────────────────────────────

from backend.llm_engine import get_recommendations


TOPIC_ORDER = [
    "Cell Structure",
    "Biomolecules",
    "DNA Replication",
    "Transcription & Translation",
    "PCR Techniques",
    "Gel Electrophoresis",
    "Mendelian Genetics",
    "CRISPR-Cas9",
    "Gene Therapy",
    "Bioinformatics",
]


def get_next_topic(scores: list) -> str:
    """
    Simple rule-based next topic suggester.
    scores = [{ topic, percentage }]
    """
    completed = {s["topic"] for s in scores if s["percentage"] >= 70}
    for topic in TOPIC_ORDER:
        if topic not in completed:
            return topic
    return "Advanced Genomics"   # all core topics done


def build_learning_path(scores: list, level: str = "intermediate") -> dict:
    """
    Returns a full personalized learning path using AI + rule-based logic.
    """
    # Use AI recommendations
    ai_recs = get_recommendations(scores, level)

    # Rule-based next topic
    next_topic = get_next_topic(scores)

    # Topics needing revision (score < 60%)
    needs_revision = [
        s["topic"] for s in scores if s["percentage"] < 60
    ]

    # Topics mastered (score >= 80%)
    mastered = [
        s["topic"] for s in scores if s["percentage"] >= 80
    ]

    return {
        "next_topic":      next_topic,
        "needs_revision":  needs_revision,
        "mastered":        mastered,
        "ai_recs":         ai_recs,
        "full_path":       TOPIC_ORDER,
    }


def calculate_overall_progress(scores: list) -> float:
    """Returns overall course completion % (0-100)."""
    if not scores:
        return 0.0
    mastered = sum(1 for s in scores if s["percentage"] >= 70)
    return round((mastered / len(TOPIC_ORDER)) * 100, 1)