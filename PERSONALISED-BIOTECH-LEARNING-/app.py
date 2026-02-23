# ─────────────────────────────────────
# app.py
# NeuroviaX AI — FastAPI Main Server
# Run with: uvicorn app:app --reload
# ─────────────────────────────────────

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import os

from database.db import get_db, init_db
from database.models import User, QuizResult, TopicProgress
from backend.llm_engine import (
    generate_lesson,
    summarize_topic,
    chat_with_tutor,
    generate_quiz,
)
from backend.evaluation import evaluate_quiz
from backend.recommendation import build_learning_path, calculate_overall_progress

# ── App Init ──
app = FastAPI(
    title="NeuroviaX AI",
    description="AI-Powered Biotechnology Learning Platform",
    version="1.0.0"
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static Files + Templates ──
app.mount("/static",    StaticFiles(directory="static"),    name="static")
templates = Jinja2Templates(directory="templates")

# ── Create DB tables on startup ──
@app.on_event("startup")
def startup():
    init_db()
    print("✅ NeuroviaX AI server started")
    print("✅ Database initialized")


# ════════════════════════════════════
#  PYDANTIC REQUEST MODELS
# ════════════════════════════════════

class RegisterRequest(BaseModel):
    full_name: str
    username:  str
    email:     str
    password:  str
    level:     str = "beginner"

class LoginRequest(BaseModel):
    username: str
    password: str

class LessonRequest(BaseModel):
    topic:    str
    level:    str = "intermediate"
    username: str

class SummaryRequest(BaseModel):
    topic:    str
    level:    str = "intermediate"

class ChatRequest(BaseModel):
    message:  str
    username: str
    level:    str = "intermediate"
    history:  List[dict] = []

class QuizRequest(BaseModel):
    topic:         str
    level:         str = "intermediate"
    num_questions: int = 5
    username:      str

class SubmitQuizRequest(BaseModel):
    username:  str
    topic:     str
    mode:      str = "topic"
    questions: List[dict]
    answers:   List[int]


# ════════════════════════════════════
#  PAGE ROUTES (serve HTML files)
# ════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/learn", response_class=HTMLResponse)
def learn_page(request: Request):
    return templates.TemplateResponse("learn.html", {"request": request})

@app.get("/quiz", response_class=HTMLResponse)
def quiz_page(request: Request):
    return templates.TemplateResponse("quiz.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


# ════════════════════════════════════
#  AUTH ROUTES
# ════════════════════════════════════

@app.post("/api/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    # Check duplicate username or email
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        full_name = req.full_name,
        username  = req.username,
        email     = req.email,
        password  = req.password,   # TODO: hash with bcrypt in production
        level     = req.level,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "success":  True,
        "message":  "Account created!",
        "username": user.username,
        "name":     user.full_name,
        "level":    user.level,
    }


@app.post("/api/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()

    if not user or user.password != req.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "success":  True,
        "message":  "Login successful",
        "username": user.username,
        "name":     user.full_name,
        "email":    user.email,
        "level":    user.level,
        "xp":       user.xp,
        "streak":   user.streak,
    }


# ════════════════════════════════════
#  LESSON ROUTES
# ════════════════════════════════════

@app.post("/api/lesson")
def get_lesson(req: LessonRequest, db: Session = Depends(get_db)):
    """Generate a full AI lesson on a topic."""
    try:
        lesson = generate_lesson(req.topic, req.level)

        # Update topic progress
        user = db.query(User).filter(User.username == req.username).first()
        if user:
            prog = db.query(TopicProgress).filter(
                TopicProgress.user_id == user.id,
                TopicProgress.topic   == req.topic
            ).first()
            if not prog:
                prog = TopicProgress(user_id=user.id, topic=req.topic, status="in_progress")
                db.add(prog)
                db.commit()

        return {"success": True, "topic": req.topic, "lesson": lesson}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/summary")
def get_summary(req: SummaryRequest):
    """Get a quick AI summary of a topic."""
    try:
        summary = summarize_topic(req.topic, req.level)
        return {"success": True, "topic": req.topic, "summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ════════════════════════════════════
#  CHAT ROUTE
# ════════════════════════════════════

@app.post("/api/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    """AI chatbot endpoint."""
    try:
        # Get user level from DB if available
        user = db.query(User).filter(User.username == req.username).first()
        level = user.level if user else req.level

        result = chat_with_tutor(req.message, level, req.history)
        return {"success": True, **result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ════════════════════════════════════
#  QUIZ ROUTES
# ════════════════════════════════════

@app.post("/api/quiz/generate")
def quiz_generate(req: QuizRequest, db: Session = Depends(get_db)):
    """Generate AI quiz questions for a topic."""
    try:
        user = db.query(User).filter(User.username == req.username).first()
        level = user.level if user else req.level

        questions = generate_quiz(req.topic, level, req.num_questions)
        return {
            "success":   True,
            "topic":     req.topic,
            "questions": questions,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/quiz/submit")
def quiz_submit(req: SubmitQuizRequest, db: Session = Depends(get_db)):
    """Submit quiz answers → evaluate + save to DB."""
    try:
        # Evaluate answers
        result = evaluate_quiz(req.questions, req.answers)

        # Save to DB
        user = db.query(User).filter(User.username == req.username).first()
        if user:
            # Save quiz result
            qr = QuizResult(
                user_id    = user.id,
                topic      = req.topic,
                mode       = req.mode,
                score      = result["correct"],
                total      = result["total"],
                percentage = result["percentage"],
                xp_earned  = result["xp_earned"],
            )
            db.add(qr)

            # Update user XP
            user.xp += result["xp_earned"]

            # Update topic progress
            prog = db.query(TopicProgress).filter(
                TopicProgress.user_id == user.id,
                TopicProgress.topic   == req.topic
            ).first()
            if prog:
                prog.attempts   += 1
                prog.best_score  = max(prog.best_score, result["percentage"])
                prog.status      = "mastered" if result["percentage"] >= 80 else "in_progress"
            else:
                prog = TopicProgress(
                    user_id    = user.id,
                    topic      = req.topic,
                    best_score = result["percentage"],
                    attempts   = 1,
                    status     = "mastered" if result["percentage"] >= 80 else "in_progress"
                )
                db.add(prog)

            db.commit()

        return {"success": True, "result": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ════════════════════════════════════
#  DASHBOARD / ANALYTICS ROUTES
# ════════════════════════════════════

@app.get("/api/dashboard/{username}")
def get_dashboard(username: str, db: Session = Depends(get_db)):
    """Return full analytics data for the dashboard."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # All quiz results
    results = db.query(QuizResult).filter(QuizResult.user_id == user.id).all()
    scores  = [{"topic": r.topic, "percentage": r.percentage, "taken_at": str(r.taken_at)} for r in results]

    # Topic progress
    progress = db.query(TopicProgress).filter(TopicProgress.user_id == user.id).all()
    topics   = [{"topic": p.topic, "best_score": p.best_score, "status": p.status, "attempts": p.attempts} for p in progress]

    # Build learning path + recommendations
    path = build_learning_path(scores, user.level)
    overall = calculate_overall_progress(scores)

    return {
        "success":         True,
        "username":        user.username,
        "name":            user.full_name,
        "level":           user.level,
        "xp":              user.xp,
        "streak":          user.streak,
        "total_quizzes":   len(results),
        "avg_score":       round(sum(r.percentage for r in results) / len(results), 1) if results else 0,
        "topics_studied":  len(topics),
        "overall_progress": overall,
        "recent_scores":   scores[-7:],
        "topic_progress":  topics,
        "learning_path":   path,
    }


# ════════════════════════════════════
#  HEALTH CHECK
# ════════════════════════════════════

@app.get("/api/health")
def health():
    return {"status": "online", "app": "NeuroviaX AI", "version": "1.0.0"}


# ── Run directly ──
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)