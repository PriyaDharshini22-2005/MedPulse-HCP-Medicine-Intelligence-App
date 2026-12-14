from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .collector import collect_from_pubmed, collect_from_url, seed_initial_corpus
from .database import delete_document, init_db, insert_document, query_documents
from .nlp_engine import KNOWN_MEDICINES, nlp_engine
from .schemas import (
    AnalyzeTextRequest,
    DocumentRecord,
    PubMedCollectRequest,
    UrlCollectRequest,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_initial_corpus()
    yield


app = FastAPI(
    title="MedPulse – HCP Medicine Intelligence API",
    description="AI-based NLP and ML platform analyzing medical articles and public discussions for medicine benefits, costs, side effects, and sentiments.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _safe_avg(values: list[float]) -> float:
    return round(sum(values) / len(values), 3) if values else 0.0


def _compute_aspect_stats(docs: list[DocumentRecord]) -> dict[str, Any]:
    total = len(docs) or 1
    aspect_names = ("benefits", "side_effects", "cost")
    summary: dict[str, Any] = {}
    for aspect in aspect_names:
        flag_attr = f"has_{aspect}"
        matching = [d for d in docs if getattr(d, flag_attr)]
        scores = []
        for d in matching:
            detail = next((a for a in d.aspect_details if a.aspect == aspect), None)
            if detail:
                scores.append(detail.sentiment_score)
        summary[aspect] = {
            "count": len(matching),
            "pct": round(100.0 * len(matching) / total, 1) if docs else 0.0,
            "avg_sentiment": _safe_avg(scores),
        }
    return summary


def _top_phrases(docs: list[DocumentRecord], attr: str, limit: int = 8) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    sentiments: dict[str, list[float]] = defaultdict(list)
    for d in docs:
        phrases: list[str] = getattr(d, attr)
        for p in phrases:
            counter[p] += 1
            sentiments[p].append(d.sentiment_score)
    return [
        {
            "phrase": phrase,
            "count": count,
            "avg_sentiment": _safe_avg(sentiments[phrase]),
        }
        for phrase, count in counter.most_common(limit)
    ]


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": "MedPulse HCP Medicine Intelligence"}


@app.get("/api/model-info")
def get_model_info() -> dict[str, Any]:
    m = nlp_engine.metrics
    return {
        "algorithm": m.algorithm,
        "training_samples": m.training_samples,
        "cv_scores": {
            "sentiment_accuracy": m.sentiment_cv_accuracy,
            "benefits_accuracy": m.benefits_cv_accuracy,
            "side_effects_accuracy": m.side_effects_cv_accuracy,
            "cost_accuracy": m.cost_cv_accuracy,
        },
        "supported_medicines": sorted(KNOWN_MEDICINES.keys()),
    }


@app.get("/api/dashboard")
def get_dashboard(
    medicine: str = Query(default="all"),
    source_type: str = Query(default="all"),
) -> dict[str, Any]:
    all_docs = query_documents(limit=1000)
    filtered_docs = query_documents(medicine=medicine, source_type=source_type, limit=1000)

    total = len(filtered_docs)
    med_articles = [d for d in filtered_docs if d.source_type == "medical_article"]
    pub_discussions = [d for d in filtered_docs if d.source_type == "public_discussion"]

    pos_count = sum(1 for d in filtered_docs if d.sentiment == "Positive")
    neu_count = sum(1 for d in filtered_docs if d.sentiment == "Neutral")
    neg_count = sum(1 for d in filtered_docs if d.sentiment == "Negative")

    aspect_stats = _compute_aspect_stats(filtered_docs)
    benefits_count = aspect_stats["benefits"]["count"]
    side_count = aspect_stats["side_effects"]["count"]
    cost_count = aspect_stats["cost"]["count"]

    hcp_sent = _safe_avg([d.sentiment_score for d in med_articles])
    pub_sent = _safe_avg([d.sentiment_score for d in pub_discussions])

    kpis = {
        "total_documents": total,
        "medical_articles_count": len(med_articles),
        "public_discussions_count": len(pub_discussions),
        "net_sentiment_score": _safe_avg([d.sentiment_score for d in filtered_docs]),
        "positive_pct": round(100.0 * pos_count / total, 1) if total else 0.0,
        "neutral_pct": round(100.0 * neu_count / total, 1) if total else 0.0,
        "negative_pct": round(100.0 * neg_count / total, 1) if total else 0.0,
        "benefits_mention_pct": aspect_stats["benefits"]["pct"],
        "side_effects_mention_pct": aspect_stats["side_effects"]["pct"],
        "cost_mention_pct": aspect_stats["cost"]["pct"],
        "benefit_risk_ratio": round(benefits_count / max(1, side_count), 2) if total else 0.0,
        "hcp_sentiment": hcp_sent,
        "public_sentiment": pub_sent,
        "hcp_vs_public_gap": round(hcp_sent - pub_sent, 3),
    }

    # Monthly trend (grouped by YYYY-MM)
    month_buckets: dict[str, list[DocumentRecord]] = defaultdict(list)
    for d in filtered_docs:
        month_key = d.published_at[:7]
        month_buckets[month_key].append(d)

    sentiment_trend = []
    for month in sorted(month_buckets.keys()):
        bucket = month_buckets[month]
        m_art = [d.sentiment_score for d in bucket if d.source_type == "medical_article"]
        p_dis = [d.sentiment_score for d in bucket if d.source_type == "public_discussion"]
        sentiment_trend.append(
            {
                "month": month,
                "overall_sentiment": _safe_avg([d.sentiment_score for d in bucket]),
                "medical_article_sentiment": _safe_avg(m_art) if m_art else None,
                "public_discussion_sentiment": _safe_avg(p_dis) if p_dis else None,
                "volume": len(bucket),
                "benefits_count": sum(1 for d in bucket if d.has_benefits),
                "side_effects_count": sum(1 for d in bucket if d.has_side_effects),
                "cost_count": sum(1 for d in bucket if d.has_cost),
            }
        )

    # Per-medicine comparison matrix (always computed across source_type filter, ignoring single-med filter so comparison works)
    comparison_docs = query_documents(source_type=source_type, limit=1000)
    by_med: dict[str, list[DocumentRecord]] = defaultdict(list)
    for d in comparison_docs:
        by_med[d.medicine].append(d)

    medicines_summary = []
    for med_name, docs_list in sorted(by_med.items()):
        m_total = len(docs_list)
        m_hcp = [d.sentiment_score for d in docs_list if d.source_type == "medical_article"]
        m_pub = [d.sentiment_score for d in docs_list if d.source_type == "public_discussion"]
        m_aspects = _compute_aspect_stats(docs_list)
        top_ben = _top_phrases(docs_list, "benefits_phrases", limit=1)
        top_se = _top_phrases(docs_list, "side_effect_phrases", limit=1)
        top_co = _top_phrases(docs_list, "cost_phrases", limit=1)
        medicines_summary.append(
            {
                "medicine": med_name,
                "therapeutic_area": docs_list[0].therapeutic_area,
                "total_mentions": m_total,
                "avg_sentiment": _safe_avg([d.sentiment_score for d in docs_list]),
                "hcp_sentiment": _safe_avg(m_hcp),
                "public_sentiment": _safe_avg(m_pub),
                "positive_pct": round(100.0 * sum(1 for d in docs_list if d.sentiment == "Positive") / m_total, 1),
                "negative_pct": round(100.0 * sum(1 for d in docs_list if d.sentiment == "Negative") / m_total, 1),
                "benefits_pct": m_aspects["benefits"]["pct"],
                "side_effects_pct": m_aspects["side_effects"]["pct"],
                "cost_pct": m_aspects["cost"]["pct"],
                "top_benefit": top_ben[0]["phrase"] if top_ben else "—",
                "top_side_effect": top_se[0]["phrase"] if top_se else "—",
                "top_cost_concern": top_co[0]["phrase"] if top_co else "—",
            }
        )

    medicines_summary.sort(key=lambda x: x["total_mentions"], reverse=True)

    # HCP vs Public Divergence
    med_all_for_filter = query_documents(medicine=medicine, limit=1000)
    hcp_docs = [d for d in med_all_for_filter if d.source_type == "medical_article"]
    pub_docs = [d for d in med_all_for_filter if d.source_type == "public_discussion"]
    hcp_aspects = _compute_aspect_stats(hcp_docs)
    pub_aspects = _compute_aspect_stats(pub_docs)

    hcp_vs_public = {
        "medical_articles": {
            "count": len(hcp_docs),
            "avg_sentiment": _safe_avg([d.sentiment_score for d in hcp_docs]),
            "benefits_pct": hcp_aspects["benefits"]["pct"],
            "side_effects_pct": hcp_aspects["side_effects"]["pct"],
            "cost_pct": hcp_aspects["cost"]["pct"],
        },
        "public_discussions": {
            "count": len(pub_docs),
            "avg_sentiment": _safe_avg([d.sentiment_score for d in pub_docs]),
            "benefits_pct": pub_aspects["benefits"]["pct"],
            "side_effects_pct": pub_aspects["side_effects"]["pct"],
            "cost_pct": pub_aspects["cost"]["pct"],
        },
    }

    available_medicines = sorted({d.medicine for d in all_docs})

    return {
        "kpis": kpis,
        "aspect_breakdown": aspect_stats,
        "sentiment_trend": sentiment_trend,
        "medicines_summary": medicines_summary,
        "top_phrases": {
            "benefits": _top_phrases(filtered_docs, "benefits_phrases", limit=8),
            "side_effects": _top_phrases(filtered_docs, "side_effect_phrases", limit=8),
            "cost": _top_phrases(filtered_docs, "cost_phrases", limit=8),
        },
        "hcp_vs_public": hcp_vs_public,
        "available_medicines": available_medicines,
    }


@app.get("/api/documents", response_model=list[DocumentRecord])
def list_documents(
    medicine: str = Query(default="all"),
    source_type: str = Query(default="all"),
    sentiment: str = Query(default="all"),
    aspect: str = Query(default="all"),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[DocumentRecord]:
    return query_documents(
        medicine=medicine,
        source_type=source_type,
        sentiment=sentiment,
        aspect=aspect,
        search=search,
        limit=limit,
    )


@app.post("/api/analyze")
def analyze_text(payload: AnalyzeTextRequest) -> dict[str, Any]:
    canonical_med = nlp_engine.normalize_medicine_name(payload.medicine)
    therapeutic_area = nlp_engine.get_therapeutic_area(canonical_med)
    analysis = nlp_engine.analyze(f"{payload.title}. {payload.content}", medicine_hint=canonical_med)

    saved_doc: DocumentRecord | None = None
    if payload.save_to_db:
        saved_doc = insert_document(
            medicine=canonical_med,
            therapeutic_area=therapeutic_area,
            title=payload.title,
            content=payload.content,
            source_type=payload.source_type,
            source_name=payload.source_name,
            url=payload.url,
            published_at=payload.published_at or date.today().isoformat(),
            analysis=analysis,
        )

    return {
        "medicine": canonical_med,
        "therapeutic_area": therapeutic_area,
        "analysis": analysis.model_dump(),
        "saved_document": saved_doc.model_dump() if saved_doc else None,
    }


@app.post("/api/collect/pubmed")
def api_collect_pubmed(payload: PubMedCollectRequest) -> dict[str, Any]:
    return collect_from_pubmed(payload.medicine, max_results=payload.max_results)


@app.post("/api/collect/url")
def api_collect_url(payload: UrlCollectRequest) -> dict[str, Any]:
    return collect_from_url(payload.medicine, payload.url, source_type=payload.source_type)


@app.delete("/api/documents/{doc_id}")
def remove_document(doc_id: int) -> dict[str, Any]:
    deleted = delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"deleted": True, "id": doc_id}


# Serve built React frontend if present
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str) -> FileResponse:
        target = FRONTEND_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
