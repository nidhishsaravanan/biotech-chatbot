# ─────────────────────────────────────
# backend/evaluation.py
# Quiz scoring and answer evaluation
# ─────────────────────────────────────

from datetime import datetime


def evaluate_quiz(questions: list, user_answers: list) -> dict:
    """
    Evaluate quiz answers.

    questions    = [{ question, options, correct_index, explanation }]
    user_answers = [0, 2, 1, 3, 1]  ← list of chosen option indices

    Returns full result dict.
    """
    total   = len(questions)
    correct = 0
    review  = []

    for i, (q, ans) in enumerate(zip(questions, user_answers)):
        is_correct = (ans == q["correct_index"])
        if is_correct:
            correct += 1
        review.append({
            "question":     q["question"],
            "your_answer":  q["options"][ans] if ans < len(q["options"]) else "—",
            "correct":      q["options"][q["correct_index"]],
            "is_correct":   is_correct,
            "explanation":  q.get("explanation", ""),
        })

    percentage = round((correct / total) * 100, 1) if total > 0 else 0.0
    xp_earned  = correct * 10

    return {
        "total":      total,
        "correct":    correct,
        "wrong":      total - correct,
        "percentage": percentage,
        "xp_earned":  xp_earned,
        "grade":      _get_grade(percentage),
        "feedback":   _get_feedback(percentage),
        "review":     review,
        "taken_at":   datetime.utcnow().isoformat(),
    }


def _get_grade(pct: float) -> str:
    if pct >= 90: return "A+"
    if pct >= 80: return "A"
    if pct >= 70: return "B"
    if pct >= 60: return "C"
    if pct >= 50: return "D"
    return "F"


def _get_feedback(pct: float) -> str:
    if pct >= 90: return "Outstanding! You've mastered this topic 🏆"
    if pct >= 75: return "Great job! Strong understanding shown 🎉"
    if pct >= 60: return "Good effort! A few areas to review 📚"
    if pct >= 40: return "Keep going! Revisit the lesson and retry 💡"
    return "Don't give up! Study the lesson carefully and try again 🔬"