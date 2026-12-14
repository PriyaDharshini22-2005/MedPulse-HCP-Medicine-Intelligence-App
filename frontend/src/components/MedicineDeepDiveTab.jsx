import React from "react";
import { AlertTriangle, BookOpen, CheckCircle2, DollarSign, MessageCircle, ShieldAlert } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export default function MedicineDeepDiveTab({
  dashboard,
  documents,
  selectedMedicine,
  onSelectMedicine,
}) {
  const { available_medicines, medicines_summary, top_phrases, hcp_vs_public } = dashboard;
  const activeMed =
    selectedMedicine !== "all" ? selectedMedicine : available_medicines[0] || "";
  const medSummary = medicines_summary.find((m) => m.medicine === activeMed);

  const aspectProfileData = medSummary
    ? [
        { aspect: "Benefits", percentage: medSummary.benefits_pct, fill: "#059669" },
        { aspect: "Side Effects", percentage: medSummary.side_effects_pct, fill: "#e11d48" },
        { aspect: "Cost & Access", percentage: medSummary.cost_pct, fill: "#4f46e5" },
      ]
    : [];

  const medDocs = documents.filter((d) => !activeMed || d.medicine === activeMed);

  return (
    <div>
      {/* Medicine Selector Pills */}
      <div className="med-pills">
        {available_medicines.map((med) => (
          <button
            key={med}
            type="button"
            className={`med-pill ${activeMed === med ? "active" : ""}`}
            onClick={() => onSelectMedicine(med)}
          >
            {med}
          </button>
        ))}
      </div>

      {!medSummary ? (
        <div className="card">
          <p className="card-subtitle">Select a medicine above to inspect its intelligence profile.</p>
        </div>
      ) : (
        <>
          {/* Summary Banner */}
          <div className="card" style={{ marginBottom: 18 }}>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 16,
              }}
            >
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <h2 style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>{medSummary.medicine}</h2>
                  <span className="badge badge-teal">{medSummary.therapeutic_area}</span>
                </div>
                <p className="card-subtitle" style={{ marginTop: 6 }}>
                  {medSummary.total_mentions} analyzed sources • {medSummary.positive_pct}% positive •{" "}
                  {medSummary.negative_pct}% negative
                </p>
              </div>

              <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "var(--blue-soft)",
                    border: "1px solid #bae6fd",
                  }}
                >
                  <div style={{ fontSize: 11, fontWeight: 700, color: "var(--blue)", textTransform: "uppercase" }}>
                    Medical Articles (HCP)
                  </div>
                  <div className="tabular" style={{ fontSize: 20, fontWeight: 800, marginTop: 2 }}>
                    {medSummary.hcp_sentiment >= 0 ? "+" : ""}
                    {medSummary.hcp_sentiment.toFixed(2)}
                  </div>
                </div>
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: 10,
                    background: "var(--teal-soft)",
                    border: "1px solid #99f6e4",
                  }}
                >
                  <div style={{ fontSize: 11, fontWeight: 700, color: "var(--teal-dark)", textTransform: "uppercase" }}>
                    Public Discussions
                  </div>
                  <div className="tabular" style={{ fontSize: 20, fontWeight: 800, marginTop: 2 }}>
                    {medSummary.public_sentiment >= 0 ? "+" : ""}
                    {medSummary.public_sentiment.toFixed(2)}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="grid-2-equal">
            <div className="card">
              <div className="card-title-row">
                <div>
                  <h3 className="card-title">4-Pillar Aspect Footprint</h3>
                  <p className="card-subtitle">Share of {activeMed} sources flagging each intelligence dimension</p>
                </div>
              </div>
              <div style={{ width: "100%", height: 220 }}>
                <ResponsiveContainer>
                  <BarChart data={aspectProfileData} layout="vertical" margin={{ top: 5, right: 20, left: 20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                    <YAxis type="category" dataKey="aspect" width={100} tick={{ fontSize: 12.5, fontWeight: 600 }} />
                    <Tooltip />
                    <Bar dataKey="percentage" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-title-row">
                <div>
                  <h3 className="card-title">HCP Literature vs Public Reality Check</h3>
                  <p className="card-subtitle">Comparing clinical focus with patient-reported concerns</p>
                </div>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 6 }}>
                <div className="evidence-box">
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, color: "var(--blue)" }}>
                    <BookOpen size={15} />
                    Medical Articles ({hcp_vs_public.medical_articles.count})
                  </div>
                  <div>
                    Benefits mentioned in <strong>{hcp_vs_public.medical_articles.benefits_pct}%</strong> • Side effects in{" "}
                    <strong>{hcp_vs_public.medical_articles.side_effects_pct}%</strong> • Cost in{" "}
                    <strong>{hcp_vs_public.medical_articles.cost_pct}%</strong>
                  </div>
                </div>
                <div className="evidence-box">
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, color: "var(--teal-dark)" }}>
                    <MessageCircle size={15} />
                    Public Discussions ({hcp_vs_public.public_discussions.count})
                  </div>
                  <div>
                    Benefits mentioned in <strong>{hcp_vs_public.public_discussions.benefits_pct}%</strong> • Side effects in{" "}
                    <strong>{hcp_vs_public.public_discussions.side_effects_pct}%</strong> • Cost in{" "}
                    <strong>{hcp_vs_public.public_discussions.cost_pct}%</strong>
                  </div>
                </div>
                <div className="alert alert-info">
                  <ShieldAlert size={16} />
                  <span>
                    {hcp_vs_public.public_discussions.cost_pct > hcp_vs_public.medical_articles.cost_pct
                      ? "Public discussions emphasize cost & payer access barriers more frequently than clinical literature."
                      : "Clinical articles and public discussions show aligned coverage of access and tolerability."}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Extracted Signals for this medicine */}
          <div className="grid-3">
            <div className="card">
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 12 }}>
                <CheckCircle2 size={16} color="var(--pos)" /> Extracted Benefits
              </h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {top_phrases.benefits.length === 0 ? (
                  <span className="card-subtitle">None detected</span>
                ) : (
                  top_phrases.benefits.map((p) => (
                    <span className="badge badge-pos" key={p.phrase}>
                      {p.phrase} ({p.count})
                    </span>
                  ))
                )}
              </div>
            </div>
            <div className="card">
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 12 }}>
                <AlertTriangle size={16} color="var(--neg)" /> Side Effects &amp; Risks
              </h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {top_phrases.side_effects.length === 0 ? (
                  <span className="card-subtitle">None detected</span>
                ) : (
                  top_phrases.side_effects.map((p) => (
                    <span className="badge badge-neg" key={p.phrase}>
                      {p.phrase} ({p.count})
                    </span>
                  ))
                )}
              </div>
            </div>
            <div className="card">
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 12 }}>
                <DollarSign size={16} color="var(--cost)" /> Cost &amp; Access Signals
              </h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {top_phrases.cost.length === 0 ? (
                  <span className="card-subtitle">None detected</span>
                ) : (
                  top_phrases.cost.map((p) => (
                    <span className="badge badge-cost" key={p.phrase}>
                      {p.phrase} ({p.count})
                    </span>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Evidence feed */}
          <div className="card">
            <div className="card-title-row">
              <div>
                <h3 className="card-title">Analyzed Evidence Feed for {activeMed}</h3>
                <p className="card-subtitle">Showing {medDocs.length} medical articles and public discussions</p>
              </div>
            </div>
            <div className="doc-list">
              {medDocs.map((doc) => (
                <div className="doc-card" key={doc.id}>
                  <div className="doc-meta">
                    <div className="doc-badges">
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
                        }`}
                      >
                        {doc.sentiment} ({doc.sentiment_score >= 0 ? "+" : ""}
                        {doc.sentiment_score.toFixed(2)})
                      </span>
                      {doc.has_benefits && <span className="badge badge-pos">Benefits</span>}
                      {doc.has_side_effects && <span className="badge badge-neg">Side Effects</span>}
                      {doc.has_cost && <span className="badge badge-cost">Cost</span>}
                    </div>
                    <span className="mono" style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {doc.source_name} • {doc.published_at}
                    </span>
                  </div>
                  <h4 className="doc-title">{doc.title}</h4>
                  <p className="doc-body">{doc.content}</p>
                  <div className="evidence-box">
                    <strong>NLP Summary:</strong> {doc.summary_insight}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
