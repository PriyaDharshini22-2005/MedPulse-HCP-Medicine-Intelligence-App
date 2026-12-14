import React from "react";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  DollarSign,
  FileText,
  MessageSquare,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function SentimentBadge({ score }) {
  const label = score >= 0.16 ? "Positive" : score <= -0.16 ? "Negative" : "Neutral";
  const cls = score >= 0.16 ? "badge-pos" : score <= -0.16 ? "badge-neg" : "badge-neu";
  return (
    <span className={`badge ${cls} tabular`}>
      {label} ({score >= 0 ? "+" : ""}
      {score.toFixed(2)})
    </span>
  );
}

export default function OverviewTab({ dashboard, onSelectMedicine }) {
  const { kpis, sentiment_trend, hcp_vs_public, top_phrases, medicines_summary } = dashboard;

  const divergenceData = [
    {
      metric: "Benefits Mention %",
      "Medical Articles (HCP)": hcp_vs_public.medical_articles.benefits_pct,
      "Public Discussions": hcp_vs_public.public_discussions.benefits_pct,
    },
    {
      metric: "Side Effects Mention %",
      "Medical Articles (HCP)": hcp_vs_public.medical_articles.side_effects_pct,
      "Public Discussions": hcp_vs_public.public_discussions.side_effects_pct,
    },
    {
      metric: "Cost & Access %",
      "Medical Articles (HCP)": hcp_vs_public.medical_articles.cost_pct,
      "Public Discussions": hcp_vs_public.public_discussions.cost_pct,
    },
  ];

  const renderPhraseColumn = (title, subtitle, items, color, emptyText) => {
    const maxCount = Math.max(1, ...items.map((i) => i.count));
    return (
      <div className="card">
        <div className="card-title-row">
          <div>
            <h3 className="card-title">{title}</h3>
            <p className="card-subtitle">{subtitle}</p>
          </div>
        </div>
        {items.length === 0 ? (
          <p className="card-subtitle">{emptyText}</p>
        ) : (
          <div className="phrase-list">
            {items.slice(0, 6).map((item) => (
              <div className="phrase-item" key={item.phrase}>
                <div className="phrase-top">
                  <span>{item.phrase}</span>
                  <span className="tabular mono" style={{ fontSize: 12, color: "var(--text-muted)" }}>
                    {item.count} mentions
                  </span>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((item.count / maxCount) * 100)}%`,
                      background: color,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div>
      {/* Executive KPI Strip */}
      <div className="kpi-grid">
        <div className="card kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Analyzed Sources</span>
            <div className="kpi-icon" style={{ background: "var(--teal-soft)", color: "var(--teal-dark)" }}>
              <FileText size={17} />
            </div>
          </div>
          <div className="kpi-value tabular">{kpis.total_documents}</div>
          <div className="kpi-sub">
            <span className="badge badge-blue">{kpis.medical_articles_count} Articles</span>
            <span className="badge badge-slate">{kpis.public_discussions_count} Discussions</span>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Net Sentiment Index</span>
            <div className="kpi-icon" style={{ background: "var(--blue-soft)", color: "var(--blue)" }}>
              <TrendingUp size={17} />
            </div>
          </div>
          <div className="kpi-value tabular">
            {kpis.net_sentiment_score >= 0 ? "+" : ""}
            {kpis.net_sentiment_score.toFixed(2)}
          </div>
          <div className="kpi-sub tabular">
            <span style={{ color: "var(--pos)", fontWeight: 600 }}>{kpis.positive_pct}% Pos</span>
            <span>•</span>
            <span style={{ color: "var(--warn)", fontWeight: 600 }}>{kpis.neutral_pct}% Neu</span>
            <span>•</span>
            <span style={{ color: "var(--neg)", fontWeight: 600 }}>{kpis.negative_pct}% Neg</span>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Benefits Coverage</span>
            <div className="kpi-icon" style={{ background: "var(--pos-soft)", color: "var(--pos)" }}>
              <CheckCircle2 size={17} />
            </div>
          </div>
          <div className="kpi-value tabular">{kpis.benefits_mention_pct}%</div>
          <div className="kpi-sub">
            Benefit-to-Risk Ratio: <strong className="tabular">{kpis.benefit_risk_ratio}x</strong>
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Side Effects Signal</span>
            <div className="kpi-icon" style={{ background: "var(--neg-soft)", color: "var(--neg)" }}>
              <AlertTriangle size={17} />
            </div>
          </div>
          <div className="kpi-value tabular">{kpis.side_effects_mention_pct}%</div>
          <div className="kpi-sub">Safety &amp; tolerability mentions across sources</div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Cost &amp; Access Mentions</span>
            <div className="kpi-icon" style={{ background: "var(--cost-soft)", color: "var(--cost)" }}>
              <DollarSign size={17} />
            </div>
          </div>
          <div className="kpi-value tabular">{kpis.cost_mention_pct}%</div>
          <div className="kpi-sub">
            HCP vs Public gap:{" "}
            <strong className="tabular">
              {kpis.hcp_vs_public_gap >= 0 ? "+" : ""}
              {kpis.hcp_vs_public_gap.toFixed(2)}
            </strong>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid-2">
        <div className="card">
          <div className="card-title-row">
            <div>
              <h3 className="card-title">Sentiment Trajectory: Medical Articles vs Public Discussions</h3>
              <p className="card-subtitle">Monthly NLP sentiment polarity (-1.0 negative to +1.0 positive)</p>
            </div>
            <Activity size={18} color="var(--teal)" />
          </div>
          <div style={{ width: "100%", height: 270 }}>
            <ResponsiveContainer>
              <AreaChart data={sentiment_trend} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="gradMed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0284c7" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#0284c7" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradPub" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0d9488" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#0d9488" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#64748b" }} />
                <YAxis domain={[-1, 1]} tick={{ fontSize: 12, fill: "#64748b" }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: 10,
                    border: "1px solid #e2e8f0",
                    fontSize: 12.5,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="medical_article_sentiment"
                  name="Medical Articles (HCP)"
                  stroke="#0284c7"
                  strokeWidth={2.4}
                  fill="url(#gradMed)"
                  connectNulls
                />
                <Area
                  type="monotone"
                  dataKey="public_discussion_sentiment"
                  name="Public Discussions"
                  stroke="#0d9488"
                  strokeWidth={2.4}
                  fill="url(#gradPub)"
                  connectNulls
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title-row">
            <div>
              <h3 className="card-title">Aspect Prevalence: HCP Literature vs Public Forum</h3>
              <p className="card-subtitle">Percentage of sources discussing benefits, side effects, and cost</p>
            </div>
            <MessageSquare size={18} color="var(--blue)" />
          </div>
          <div style={{ width: "100%", height: 270 }}>
            <ResponsiveContainer>
              <BarChart data={divergenceData} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11.5, fill: "#64748b" }} />
                <YAxis unit="%" domain={[0, 100]} tick={{ fontSize: 12, fill: "#64748b" }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: 10,
                    border: "1px solid #e2e8f0",
                    fontSize: 12.5,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Medical Articles (HCP)" fill="#0284c7" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Public Discussions" fill="#0d9488" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 3-Column Extracted Signals */}
      <div className="grid-3">
        {renderPhraseColumn(
          "Top Clinical Benefits Identified",
          "Extracted efficacy & outcome themes",
          top_phrases.benefits,
          "var(--pos)",
          "No benefit phrases matched current filter."
        )}
        {renderPhraseColumn(
          "Top Side Effects & Safety Signals",
          "Adverse events & tolerability concerns",
          top_phrases.side_effects,
          "var(--neg)",
          "No side-effect signals matched current filter."
        )}
        {renderPhraseColumn(
          "Top Cost & Access Barriers",
          "Pricing, prior auth, & coverage themes",
          top_phrases.cost,
          "var(--cost)",
          "No cost/access themes matched current filter."
        )}
      </div>

      {/* Medicine Intelligence Matrix */}
      <div className="card">
        <div className="card-title-row">
          <div>
            <h3 className="card-title">Medicine Intelligence Comparison Matrix</h3>
            <p className="card-subtitle">Click any medicine row to inspect its deep-dive profile, divergence, and evidence</p>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Medicine</th>
                <th>Therapeutic Area</th>
                <th>Mentions</th>
                <th>Net Sentiment</th>
                <th>HCP vs Public</th>
                <th>Benefits</th>
                <th>Side Effects</th>
                <th>Cost / Access</th>
                <th>Key Signal</th>
              </tr>
            </thead>
            <tbody>
              {medicines_summary.map((row) => (
                <tr
                  key={row.medicine}
                  className="clickable-row"
                  onClick={() => onSelectMedicine(row.medicine)}
                >
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700 }}>
                      {row.medicine}
                      <ArrowUpRight size={14} color="var(--teal)" />
                    </div>
                  </td>
                  <td style={{ color: "var(--text-secondary)" }}>{row.therapeutic_area}</td>
                  <td className="tabular mono" style={{ fontWeight: 600 }}>
                    {row.total_mentions}
                  </td>
                  <td>
                    <SentimentBadge score={row.avg_sentiment} />
                  </td>
                  <td className="tabular mono" style={{ fontSize: 12 }}>
                    <span style={{ color: "var(--blue)" }}>HCP {row.hcp_sentiment.toFixed(2)}</span>
                    {" / "}
                    <span style={{ color: "var(--teal-dark)" }}>Pub {row.public_sentiment.toFixed(2)}</span>
                  </td>
                  <td className="tabular" style={{ color: "var(--pos)", fontWeight: 600 }}>
                    {row.benefits_pct}%
                  </td>
                  <td className="tabular" style={{ color: "var(--neg)", fontWeight: 600 }}>
                    {row.side_effects_pct}%
                  </td>
                  <td className="tabular" style={{ color: "var(--cost)", fontWeight: 600 }}>
                    {row.cost_pct}%
                  </td>
                  <td style={{ fontSize: 12, color: "var(--text-secondary)", maxWidth: 230 }}>
                    {row.top_benefit !== "—" ? row.top_benefit : row.top_side_effect}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
