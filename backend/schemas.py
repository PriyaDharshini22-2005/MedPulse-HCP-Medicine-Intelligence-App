from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


SourceType = Literal["medical_article", "public_discussion"]
SentimentLabel = Literal["Positive", "Neutral", "Negative"]


class AspectScore(BaseModel):
    aspect: Literal["benefits", "side_effects", "cost"]
    detected: bool
    confidence: float = Field(ge=0.0, le=1.0)
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    matched_terms: list[str] = Field(default_factory=list)
    evidence_sentences: list[str] = Field(default_factory=list)


class NLPAnalysisResult(BaseModel):
    sentiment: SentimentLabel
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    probabilities: dict[str, float]
    aspects: list[AspectScore]
    benefits_phrases: list[str] = Field(default_factory=list)
    side_effect_phrases: list[str] = Field(default_factory=list)
    cost_phrases: list[str] = Field(default_factory=list)
    detected_medicines: list[str] = Field(default_factory=list)
    summary_insight: str


class AnalyzeTextRequest(BaseModel):
    medicine: str = Field(min_length=1, max_length=120)
    title: str = Field(default="Submitted Clinical / Discussion Note", max_length=300)
    content: str = Field(min_length=10)
    source_type: SourceType = "public_discussion"
    source_name: str = Field(default="Manual Submission", max_length=150)
    published_at: str | None = None
    url: str | None = None
    save_to_db: bool = True


class PubMedCollectRequest(BaseModel):
    medicine: str = Field(min_length=2, max_length=120)
    max_results: int = Field(default=5, ge=1, le=15)


class UrlCollectRequest(BaseModel):
    medicine: str = Field(min_length=2, max_length=120)
    url: str = Field(min_length=8, max_length=500)
    source_type: SourceType = "medical_article"


class DocumentRecord(BaseModel):
    id: int
    medicine: str
    therapeutic_area: str
    title: str
    content: str
    source_type: SourceType
    source_name: str
    url: str | None = None
    published_at: str
    sentiment: SentimentLabel
    sentiment_score: float
    confidence: float
    has_benefits: bool
    has_side_effects: bool
    has_cost: bool
    benefits_phrases: list[str]
    side_effect_phrases: list[str]
    cost_phrases: list[str]
    summary_insight: str
    aspect_details: list[AspectScore]
