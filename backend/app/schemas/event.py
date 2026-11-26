from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

CategoryType = Literal[
    "Flood",
    "Traffic",
    "Power Outage",
    "Water Supply",
    "Crime / Security",
    "Infrastructure",
    "Weather",
    "Other",
]

SeverityType = Literal["Low", "Medium", "High"]


class ExtractedEvent(BaseModel):
    category: CategoryType
    location: str = Field(description="Specific Bengaluru locality or 'Bengaluru'")
    event_date: Optional[str] = None
    severity: SeverityType
    description: str = Field(description="Concise 1-sentence factual summary")
    entities: List[str] = Field(default_factory=list)


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str] = None
    source: str
    url: str
    published_at: Optional[str] = None


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    previous_category: Optional[str] = None
    new_category: Optional[str] = None
    previous_severity: Optional[str] = None
    new_severity: Optional[str] = None
    previous_location: Optional[str] = None
    new_location: Optional[str] = None
    notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: Optional[str] = None
    category: str
    severity: str
    location_name: str
    event_date: Optional[str] = None
    lat: float
    lon: float
    geo_accuracy: str
    entities: Optional[str] = None
    is_reviewed: bool
    processing_time_sec: Optional[float] = None
    created_at: Optional[datetime] = None
    articles: List[ArticleOut] = Field(default_factory=list)
    reviews: List[ReviewOut] = Field(default_factory=list)


class EventReviewRequest(BaseModel):
    category: Optional[CategoryType] = None
    severity: Optional[SeverityType] = None
    location_name: Optional[str] = None
    notes: Optional[str] = None