import React, { useState } from "react";
import {
  Brain,
  CheckCircle2,
  Database,
  Globe,
  Link2,
  Loader2,
  Sparkles,
} from "lucide-react";
import { analyzeText, collectPubMed, collectUrl } from "../api";

const SAMPLE_PRESETS = [
  {
    label: "GLP-1 Patient Discussion",
    medicine: "Semaglutide",
    source_type: "public_discussion",
    source_name: "Patient Metabolic Forum",
    title: "Strong A1c and weight improvement, but prior authorization & nausea hurdles",
    content:
      "After 4 months on Ozempic my HbA1c dropped from 8.6 to 6.3 and I achieved steady weight loss. Mild nausea happened during the first two weeks after dose escalation. Insurance prior authorization delayed my refill and the $920 cash price was unaffordable without the savings card.",
  },
  {
    label: "Oncology Clinical Abstract",
    medicine: "Pembrolizumab",
    source_type: "medical_article",
    source_name: "Clinical Oncology Brief",
    title: "Durable Overall Survival and Immune Safety Profile in First-Line Therapy",
    content:
      "First-line pembrolizumab achieved significant overall survival benefit and durable tumor response across PD-L1 positive patients. Immune-mediated colitis and thyroid dysfunction were observed in 12% of patients and managed with monitoring, while specialty tier coinsurance created financial toxicity barriers.",
  },
  {
    label: "Generic Statin Positive Review",
    medicine: "Atorvastatin",
    source_type: "public_discussion",
    source_name: "Heart Health Community",
    title: "LDL lowered by half with $10 generic copay and no muscle pain",
    content:
      "Started generic atorvastatin 20mg two months ago. LDL cholesterol dropped by 48% with zero muscle aches or fatigue, and the generic copay is only $10 per month through standard insurance.",
  },
];

export default function AnalyzerCollectorTab({ modelInfo, onDataUpdated }) {
  const [medicine, setMedicine] = useState("Semaglutide");
  const [sourceType, setSourceType] = useState("public_discussion");
  const [sourceName, setSourceName] = useState("Clinical / Community Note");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [saveToDb, setSaveToDb] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  // PubMed collector state
  const [pubmedMed, setPubmedMed] = useState("Semaglutide");
  const [pubmedCount, setPubmedCount] = useState(3);
  const [pubmedLoading, setPubmedLoading] = useState(false);
  const [collectorStatus, setCollectorStatus] = useState(null);

  // URL collector state
  const [urlMed, setUrlMed] = useState("Metformin");
  const [urlValue, setUrlValue] = useState("");
  const [urlSourceType, setUrlSourceType] = useState("medical_article");
  const [urlLoading, setUrlLoading] = useState(false);

  const applyPreset = (preset) => {
    setMedicine(preset.medicine);
    setSourceType(preset.source_type);
    setSourceName(preset.source_name);
    setTitle(preset.title);
    setContent(preset.content);
    setErrorMsg("");
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (content.trim().length < 10) {
      setErrorMsg("Please enter at least 10 characters of article or discussion text.");
      return;
    }
    setAnalyzing(true);
    setErrorMsg("");
    try {
      const res = await analyzeText({
        medicine: medicine.trim() || "Semaglutide",
        title: title.trim() || `${medicine} Intelligence Submission`,
        content: content.trim(),
        source_type: sourceType,
        source_name: sourceName.trim() || "Manual Submission",
        save_to_db: saveToDb,
      });
      setAnalysisResult(res);
      if (saveToDb && onDataUpdated) {
        onDataUpdated();
      }
    } catch (err) {
      setErrorMsg(err.message || "Failed to analyze text.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handlePubMedCollect = async (e) => {
    e.preventDefault();
    setPubmedLoading(true);
    setCollectorStatus(null);
    try {
      const res = await collectPubMed({
        medicine: pubmedMed.trim(),
        max_results: Number(pubmedCount),
      });
      setCollectorStatus({
        type: res.status === "ok" ? "ok" : "err",
        message: res.message,
      });
      if (res.collected > 0 && onDataUpdated) {
        onDataUpdated();
      }
    } catch (err) {
      setCollectorStatus({ type: "err", message: err.message });
    } finally {
      setPubmedLoading(false);
    }
  };

  const handleUrlCollect = async (e) => {
    e.preventDefault();
    setUrlLoading(true);
    setCollectorStatus(null);
    try {
      const res = await collectUrl({
        medicine: urlMed.trim(),
        url: urlValue.trim(),
        source_type: urlSourceType,
      });
      setCollectorStatus({
        type: res.status === "ok" ? "ok" : "err",
        message: res.message,
      });
      if (res.collected > 0 && onDataUpdated) {
        onDataUpdated();
      }
    } catch (err) {
      setCollectorStatus({ type: "err", message: err.message });
    } finally {
      setUrlLoading(false);
    }
  };

  return (
    <div className="grid-2">
      {/* Left: Live NLP / ML Analyzer */}
      <div className="card">
        <div className="card-title-row">
          <div>
            <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Brain size={18} color="var(--teal)" /> Live Medicine NLP &amp; ML Analyzer
            </h3>
            <p className="card-subtitle">
              Extract sentiment, benefits, side effects, and cost signals from any article or discussion
            </p>
          </div>
        </div>

        {/* Presets */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 14 }}>
          <span style={{ fontSize: 12, fontWeight: 600, color: "var(--text-muted)", alignSelf: "center" }}>
            Quick Presets:
          </span>
          {SAMPLE_PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              className="btn btn-secondary"
              style={{ padding: "5px 10px", fontSize: 12 }}
              onClick={() => applyPreset(p)}
            >
              {p.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleAnalyze} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div className="form-grid">
            <div>
              <label className="field-label">Medicine Name</label>
              <input
                className="input"
                value={medicine}
                onChange={(e) => setMedicine(e.target.value)}
                placeholder="e.g., Semaglutide, Atorvastatin"
              />
            </div>
            <div>
              <label className="field-label">Source Type</label>
              <select
                className="select-field"
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value)}
              >
                <option value="public_discussion">Public Discussion / Forum</option>
                <option value="medical_article">Medical Article / Clinical Study</option>
              </select>
            </div>
          </div>

          <div className="form-grid">
            <div>
              <label className="field-label">Headline / Title</label>
              <input
                className="input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Short summary title"
              />
            </div>
            <div>
              <label className="field-label">Source Name</label>
              <input
                className="input"
                value={sourceName}
                onChange={(e) => setSourceName(e.target.value)}
                placeholder="e.g., PubMed, Patient Forum"
              />
            </div>
          </div>

          <div>
            <label className="field-label">Medical Article Abstract or Public Discussion Text</label>
            <textarea
              className="textarea"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Paste clinical trial findings, physician commentary, or patient forum feedback..."
            />
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
            <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={saveToDb}
                onChange={(e) => setSaveToDb(e.target.checked)}
              />
              <span>Save analyzed record to MedPulse Dashboard</span>
            </label>

            <button className="btn btn-primary" type="submit" disabled={analyzing}>
              {analyzing ? <Loader2 size={15} className="spin" /> : <Sparkles size={15} />}
              {analyzing ? "Analyzing..." : "Analyze Medicine Intelligence"}
            </button>
          </div>
        </form>

        {errorMsg && (
          <div className="alert alert-err" style={{ marginTop: 12 }}>
            {errorMsg}
          </div>
        )}

        {analysisResult && (
          <div style={{ marginTop: 18, borderTop: "1px solid var(--border)", paddingTop: 16 }}>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8, marginBottom: 10 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <strong>{analysisResult.medicine}</strong>
                <span className="badge badge-slate">{analysisResult.therapeutic_area}</span>
              </div>
              <span
                className={`badge ${
                  analysisResult.analysis.sentiment === "Positive"
                    ? "badge-pos"
                    : analysisResult.analysis.sentiment === "Negative"
                    ? "badge-neg"
                    : "badge-neu"
                } tabular`}
              >
                {analysisResult.analysis.sentiment} ({analysisResult.analysis.sentiment_score >= 0 ? "+" : ""}
                {analysisResult.analysis.sentiment_score.toFixed(2)}) • Conf{" "}
                {Math.round(analysisResult.analysis.confidence * 100)}%
              </span>
            </div>

            <div className="alert alert-info" style={{ marginBottom: 12 }}>
              <CheckCircle2 size={16} />
              <span>{analysisResult.analysis.summary_insight}</span>
            </div>

            {/* ML Probabilities */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8, marginBottom: 12 }}>
              {["Positive", "Neutral", "Negative"].map((lbl) => (
                <div key={lbl} className="evidence-box" style={{ textAlign: "center" }}>
                  <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>{lbl} Prob</div>
                  <div className="tabular mono" style={{ fontSize: 15, fontWeight: 700 }}>
                    {Math.round((analysisResult.analysis.probabilities[lbl] || 0) * 100)}%
                  </div>
                </div>
              ))}
            </div>

            {/* Aspect Cards */}
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {analysisResult.analysis.aspects.map((asp) => (
                <div key={asp.aspect} className="evidence-box">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong style={{ textTransform: "capitalize" }}>{asp.aspect.replace("_", " ")}</strong>
                    <div style={{ display: "flex", gap: 6 }}>
                      <span className={`badge ${asp.detected ? "badge-teal" : "badge-slate"}`}>
                        {asp.detected ? "Detected" : "Not Detected"} ({Math.round(asp.confidence * 100)}%)
                      </span>
                      {asp.detected && (
                        <span className="badge badge-slate tabular">
                          Polarity {asp.sentiment_score >= 0 ? "+" : ""}
                          {asp.sentiment_score.toFixed(2)}
                        </span>
                      )}
                    </div>
                  </div>
                  {asp.matched_terms.length > 0 && (
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                      {asp.matched_terms.map((t) => (
                        <span
                          key={t}
                          className={`badge ${
                            asp.aspect === "benefits"
                              ? "badge-pos"
                              : asp.aspect === "side_effects"
                              ? "badge-neg"
                              : "badge-cost"
                          }`}
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}
                  {asp.evidence_sentences.length > 0 && (
                    <div style={{ fontSize: 12, color: "var(--text-muted)", fontStyle: "italic" }}>
                      Evidence: “{asp.evidence_sentences[0]}”
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Right: External Collectors & ML Model Transparency */}
      <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        {/* Live PubMed Collector */}
        <div className="card">
          <div className="card-title-row">
            <div>
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Globe size={18} color="var(--blue)" /> Live PubMed Medical Article Collector
              </h3>
              <p className="card-subtitle">
                Query NCBI PubMed E-utilities for peer-reviewed abstracts and auto-analyze via NLP
              </p>
            </div>
          </div>
          <form onSubmit={handlePubMedCollect} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="form-grid">
              <div>
                <label className="field-label">Medicine / Generic Name</label>
                <input
                  className="input"
                  value={pubmedMed}
                  onChange={(e) => setPubmedMed(e.target.value)}
                  placeholder="e.g., Semaglutide, Tirzepatide"
                />
              </div>
              <div>
                <label className="field-label">Max Abstracts</label>
                <select
                  className="select-field"
                  value={pubmedCount}
                  onChange={(e) => setPubmedCount(e.target.value)}
                >
                  <option value={2}>2 Articles</option>
                  <option value={3}>3 Articles</option>
                  <option value={5}>5 Articles</option>
                  <option value={8}>8 Articles</option>
                </select>
              </div>
            </div>
            <button className="btn btn-secondary" type="submit" disabled={pubmedLoading}>
              {pubmedLoading ? "Fetching PubMed Abstracts..." : "Collect & Analyze from PubMed"}
            </button>
          </form>
        </div>

        {/* Web URL Collector */}
        <div className="card">
          <div className="card-title-row">
            <div>
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Link2 size={18} color="var(--teal)" /> Article &amp; Forum URL Collector
              </h3>
              <p className="card-subtitle">Fetch any public medical news or discussion webpage and extract intelligence</p>
            </div>
          </div>
          <form onSubmit={handleUrlCollect} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="form-grid">
              <div>
                <label className="field-label">Medicine</label>
                <input
                  className="input"
                  value={urlMed}
                  onChange={(e) => setUrlMed(e.target.value)}
                />
              </div>
              <div>
                <label className="field-label">Source Category</label>
                <select
                  className="select-field"
                  value={urlSourceType}
                  onChange={(e) => setUrlSourceType(e.target.value)}
                >
                  <option value="medical_article">Medical Article</option>
                  <option value="public_discussion">Public Discussion</option>
                </select>
              </div>
            </div>
            <div>
              <label className="field-label">Webpage URL</label>
              <input
                className="input"
                type="url"
                value={urlValue}
                onChange={(e) => setUrlValue(e.target.value)}
                placeholder="https://..."
                required
              />
            </div>
            <button className="btn btn-secondary" type="submit" disabled={urlLoading}>
              {urlLoading ? "Extracting & Analyzing..." : "Fetch URL & Run NLP"}
            </button>
          </form>

          {collectorStatus && (
            <div
              className={`alert ${collectorStatus.type === "ok" ? "alert-ok" : "alert-err"}`}
              style={{ marginTop: 12 }}
            >
              {collectorStatus.message}
            </div>
          )}
        </div>

        {/* ML Pipeline Transparency Card */}
        {modelInfo && (
          <div className="card">
            <div className="card-title-row">
              <div>
                <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <Database size={18} color="var(--cost)" /> ML &amp; NLP Pipeline Diagnostics
                </h3>
                <p className="card-subtitle">{modelInfo.algorithm}</p>
              </div>
            </div>
            <div className="form-grid">
              <div className="evidence-box">
                <span>Sentiment 5-Fold CV Accuracy</span>
                <strong className="tabular mono" style={{ fontSize: 18 }}>
                  {Math.round(modelInfo.cv_scores.sentiment_accuracy * 100)}%
                </strong>
              </div>
              <div className="evidence-box">
                <span>Benefits Classifier CV</span>
                <strong className="tabular mono" style={{ fontSize: 18 }}>
                  {Math.round(modelInfo.cv_scores.benefits_accuracy * 100)}%
                </strong>
              </div>
              <div className="evidence-box">
                <span>Side Effects Classifier CV</span>
                <strong className="tabular mono" style={{ fontSize: 18 }}>
                  {Math.round(modelInfo.cv_scores.side_effects_accuracy * 100)}%
                </strong>
              </div>
              <div className="evidence-box">
                <span>Cost &amp; Access Classifier CV</span>
                <strong className="tabular mono" style={{ fontSize: 18 }}>
                  {Math.round(modelInfo.cv_scores.cost_accuracy * 100)}%
                </strong>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
