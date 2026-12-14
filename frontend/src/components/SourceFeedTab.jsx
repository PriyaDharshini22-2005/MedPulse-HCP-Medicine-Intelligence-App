import React, { useState } from "react";
import { ExternalLink, Search, Trash2 } from "lucide-react";
import { deleteDocument } from "../api";

export default function SourceFeedTab({ documents, onDataUpdated }) {
  const [search, setSearch] = useState("");
  const [sentimentFilter, setSentimentFilter] = useState("all");
  const [aspectFilter, setAspectFilter] = useState("all");

  const filtered = documents.filter((doc) => {
    if (sentimentFilter !== "all" && doc.sentiment !== sentimentFilter) return false;
    if (aspectFilter === "benefits" && !doc.has_benefits) return false;
    if (aspectFilter === "side_effects" && !doc.has_side_effects) return false;
    if (aspectFilter === "cost" && !doc.has_cost) return false;
    if (search.trim()) {
      const q = search.toLowerCase();
      const hay = `${doc.medicine} ${doc.title} ${doc.content} ${doc.source_name}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const handleDelete = async (id) => {
    await deleteDocument(id);
    if (onDataUpdated) onDataUpdated();
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: 18 }}>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "2fr 1fr 1fr",
            gap: 12,
            alignItems: "center",
          }}
        >
          <div style={{ position: "relative" }}>
            <Search
              size={16}
              color="var(--text-muted)"
              style={{ position: "absolute", left: 11, top: "50%", transform: "translateY(-50%)" }}
            />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search articles, discussions, side effects, cost barriers..."
            />
          </div>

          <select
            className="select-field"
            value={sentimentFilter}
            onChange={(e) => setSentimentFilter(e.target.value)}
          >
            <option value="all">All Sentiments</option>
            <option value="Positive">Positive Only</option>
            <option value="Neutral">Neutral Only</option>
            <option value="Negative">Negative Only</option>
          </select>

          <select
            className="select-field"
            value={aspectFilter}
            onChange={(e) => setAspectFilter(e.target.value)}
          >
            <option value="all">All Intelligence Pillars</option>
            <option value="benefits">Benefits &amp; Efficacy</option>
            <option value="side_effects">Side Effects &amp; Safety</option>
            <option value="cost">Cost &amp; Access</option>
          </select>
        </div>
      </div>

      <div style={{ marginBottom: 12, fontSize: 13, color: "var(--text-muted)", fontWeight: 600 }}>
        Showing {filtered.length} of {documents.length} analyzed sources
      </div>

      <div className="doc-list">
        {filtered.map((doc) => (
          <div className="doc-card" key={doc.id}>
            <div className="doc-meta">
              <div className="doc-badges">
                <span className="badge badge-slate" style={{ fontWeight: 700 }}>
                  {doc.medicine}
                </span>
                <span className={`badge ${doc.source_type === "medical_article" ? "badge-blue" : "badge-teal"}`}>
                  {doc.source_type === "medical_article" ? "Medical Article" : "Public Discussion"}
                </span>
                <span
                  className={`badge ${
                    doc.sentiment === "Positive"
                      ? "badge-pos"
                      : doc.sentiment === "Negative"
                      ? "badge-neg"
                      : "badge-neu"
                  } tabular`}
                >
                  {doc.sentiment} ({doc.sentiment_score >= 0 ? "+" : ""}
                  {doc.sentiment_score.toFixed(2)})
                </span>
                {doc.has_benefits && <span className="badge badge-pos">Benefits</span>}
                {doc.has_side_effects && <span className="badge badge-neg">Side Effects</span>}
                {doc.has_cost && <span className="badge badge-cost">Cost</span>}
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span className="mono" style={{ fontSize: 12, color: "var(--text-muted)" }}>
                  {doc.source_name} • {doc.published_at}
                </span>
                {doc.url && (
                  <a
                    href={doc.url}
                    target="_blank"
                    rel="noreferrer"
                    title="Open source URL"
                    style={{ color: "var(--blue)", display: "inline-flex" }}
                  >
                    <ExternalLink size={15} />
                  </a>
                )}
                <button
                  type="button"
                  className="btn btn-danger-ghost"
                  title="Remove record"
                  onClick={() => handleDelete(doc.id)}
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>

            <h4 className="doc-title">{doc.title}</h4>
            <p className="doc-body">{doc.content}</p>

            {(doc.benefits_phrases.length > 0 ||
              doc.side_effect_phrases.length > 0 ||
              doc.cost_phrases.length > 0) && (
              <div className="evidence-box">
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {doc.benefits_phrases.map((p) => (
                    <span className="badge badge-pos" key={`b-${p}`}>
                      + {p}
                    </span>
                  ))}
                  {doc.side_effect_phrases.map((p) => (
                    <span className="badge badge-neg" key={`s-${p}`}>
                      ! {p}
                    </span>
                  ))}
                  {doc.cost_phrases.map((p) => (
                    <span className="badge badge-cost" key={`c-${p}`}>
                      $ {p}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
