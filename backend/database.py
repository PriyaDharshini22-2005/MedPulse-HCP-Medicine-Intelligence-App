from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .schemas import AspectScore, DocumentRecord, NLPAnalysisResult, SourceType


DB_PATH = Path(__file__).resolve().parent.parent / "medpulse.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                medicine TEXT NOT NULL,
                therapeutic_area TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_name TEXT NOT NULL,
                url TEXT,
                published_at TEXT NOT NULL,
                sentiment TEXT NOT NULL,
                sentiment_score REAL NOT NULL,
                confidence REAL NOT NULL,
                has_benefits INTEGER NOT NULL,
                has_side_effects INTEGER NOT NULL,
                has_cost INTEGER NOT NULL,
                benefits_phrases TEXT NOT NULL,
                side_effect_phrases TEXT NOT NULL,
                cost_phrases TEXT NOT NULL,
                summary_insight TEXT NOT NULL,
                aspect_details TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_docs_medicine ON documents(medicine)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_docs_source ON documents(source_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_docs_published ON documents(published_at)")
        conn.commit()


def count_documents() -> int:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM documents").fetchone()
        return int(row["cnt"]) if row else 0


def insert_document(
    *,
    medicine: str,
    therapeutic_area: str,
    title: str,
    content: str,
    source_type: SourceType,
    source_name: str,
    url: str | None,
    published_at: str,
    analysis: NLPAnalysisResult,
) -> DocumentRecord:
    benefits_aspect = next((a for a in analysis.aspects if a.aspect == "benefits"), None)
    side_aspect = next((a for a in analysis.aspects if a.aspect == "side_effects"), None)
    cost_aspect = next((a for a in analysis.aspects if a.aspect == "cost"), None)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (
                medicine, therapeutic_area, title, content, source_type, source_name,
                url, published_at, sentiment, sentiment_score, confidence,
                has_benefits, has_side_effects, has_cost,
                benefits_phrases, side_effect_phrases, cost_phrases,
                summary_insight, aspect_details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                medicine,
                therapeutic_area,
                title,
                content,
                source_type,
                source_name,
                url,
                published_at,
                analysis.sentiment,
                analysis.sentiment_score,
                analysis.confidence,
                1 if (benefits_aspect and benefits_aspect.detected) else 0,
                1 if (side_aspect and side_aspect.detected) else 0,
                1 if (cost_aspect and cost_aspect.detected) else 0,
                json.dumps(analysis.benefits_phrases),
                json.dumps(analysis.side_effect_phrases),
                json.dumps(analysis.cost_phrases),
                analysis.summary_insight,
                json.dumps([a.model_dump() for a in analysis.aspects]),
            ),
        )
        conn.commit()
        doc_id = int(cursor.lastrowid)

    return get_document_by_id(doc_id)  # type: ignore[return-value]


def _row_to_document(row: sqlite3.Row) -> DocumentRecord:
    aspect_raw = json.loads(row["aspect_details"])
    return DocumentRecord(
        id=int(row["id"]),
        medicine=row["medicine"],
        therapeutic_area=row["therapeutic_area"],
        title=row["title"],
        content=row["content"],
        source_type=row["source_type"],
        source_name=row["source_name"],
        url=row["url"],
        published_at=row["published_at"],
        sentiment=row["sentiment"],
        sentiment_score=float(row["sentiment_score"]),
        confidence=float(row["confidence"]),
        has_benefits=bool(row["has_benefits"]),
        has_side_effects=bool(row["has_side_effects"]),
        has_cost=bool(row["has_cost"]),
        benefits_phrases=json.loads(row["benefits_phrases"]),
        side_effect_phrases=json.loads(row["side_effect_phrases"]),
        cost_phrases=json.loads(row["cost_phrases"]),
        summary_insight=row["summary_insight"],
        aspect_details=[AspectScore(**item) for item in aspect_raw],
    )


def get_document_by_id(doc_id: int) -> DocumentRecord | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return _row_to_document(row) if row else None


def query_documents(
    *,
    medicine: str | None = None,
    source_type: str | None = None,
    sentiment: str | None = None,
    aspect: str | None = None,
    search: str | None = None,
    limit: int = 100,
) -> list[DocumentRecord]:
    clauses: list[str] = []
    params: list[Any] = []

    if medicine and medicine.lower() != "all":
        clauses.append("LOWER(medicine) = LOWER(?)")
        params.append(medicine)
    if source_type and source_type != "all":
        clauses.append("source_type = ?")
        params.append(source_type)
    if sentiment and sentiment != "all":
        clauses.append("LOWER(sentiment) = LOWER(?)")
        params.append(sentiment)
    if aspect == "benefits":
        clauses.append("has_benefits = 1")
    elif aspect == "side_effects":
        clauses.append("has_side_effects = 1")
    elif aspect == "cost":
        clauses.append("has_cost = 1")
    if search:
        clauses.append("(LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(medicine) LIKE ?)")
        pattern = f"%{search.lower()}%"
        params.extend([pattern, pattern, pattern])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM documents {where_sql} ORDER BY published_at DESC, id DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_document(r) for r in rows]


def delete_document(doc_id: int) -> bool:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
        return cur.rowcount > 0
