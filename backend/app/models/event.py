from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    category = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)
    location_name = Column(String(200), nullable=False)
    event_date = Column(String(50), nullable=True)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    geo_accuracy = Column(String(100), nullable=False)
    entities = Column(Text, nullable=True)  # Comma-separated organizations/entities
    is_reviewed = Column(Boolean, default=False, nullable=False)
    processing_time_sec = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    articles = relationship("Article", back_populates="event", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="event", cascade="all, delete-orphan")


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    source = Column(String(150), nullable=False)
    url = Column(Text, unique=True, nullable=False, index=True)
    published_at = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    event = relationship("Event", back_populates="articles")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_category = Column(String(50), nullable=True)
    new_category = Column(String(50), nullable=True)
    previous_severity = Column(String(20), nullable=True)
    new_severity = Column(String(20), nullable=True)
    previous_location = Column(String(200), nullable=True)
    new_location = Column(String(200), nullable=True)
    notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    event = relationship("Event", back_populates="reviews")