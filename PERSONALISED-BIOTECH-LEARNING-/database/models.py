# ─────────────────────────────────────
# database/models.py
# SQLAlchemy table schemas
# ─────────────────────────────────────

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from database.db import Base
from datetime import datetime


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    full_name  = Column(String,  nullable=False)
    username   = Column(String,  unique=True, index=True, nullable=False)
    email      = Column(String,  unique=True, index=True, nullable=False)
    password   = Column(String,  nullable=False)          # plain text for now (hash later)
    level      = Column(String,  default="beginner")      # beginner / intermediate / advanced
    xp         = Column(Integer, default=0)
    streak     = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    quiz_results = relationship("QuizResult", back_populates="user")
    progress     = relationship("TopicProgress", back_populates="user")


class QuizResult(Base):
    __tablename__ = "quiz_results"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic      = Column(String,  nullable=False)          # topic name or "Full Course"
    mode       = Column(String,  default="topic")         # topic / full
    score      = Column(Integer, nullable=False)          # correct answers count
    total      = Column(Integer, nullable=False)          # total questions
    percentage = Column(Float,   nullable=False)          # 0–100
    xp_earned  = Column(Integer, default=0)
    taken_at   = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="quiz_results")


class TopicProgress(Base):
    __tablename__ = "topic_progress"

    id           = Column(Integer, primary_key=True, index=True)
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic        = Column(String,  nullable=False)
    best_score   = Column(Float,   default=0.0)
    attempts     = Column(Integer, default=0)
    status       = Column(String,  default="not_started")  # not_started / in_progress / mastered
    last_studied = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="progress")