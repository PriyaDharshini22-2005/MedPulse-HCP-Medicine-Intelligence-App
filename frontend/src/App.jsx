import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  FileSearch,
  FlaskConical,
  Microscope,
  RefreshCw,
} from "lucide-react";
import { fetchDashboard, fetchDocuments, fetchModelInfo } from "./api";
import OverviewTab from "./components/OverviewTab";
import MedicineDeepDiveTab from "./components/MedicineDeepDiveTab";
import AnalyzerCollectorTab from "./components/AnalyzerCollectorTab";
import SourceFeedTab from "./components/SourceFeedTab";

const TABS = [
  { id: "overview", label: "Intelligence Overview", icon: BarChart3 },
  { id: "deepdive", label: "Medicine Deep-Dive", icon: Microscope },
  { id: "analyzer", label: "Live NLP Analyzer & Collector", icon: FlaskConical },
  { id: "feed", label: "Source Explorer", icon: FileSearch },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [medicineFilter, setMedicineFilter] = useState("all");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [dashboard, setDashboard] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [modelInfo, setModelInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dashData, docsData, mInfo] = await Promise.all([
        fetchDashboard({ medicine: medicineFilter, sourceType: sourceFilter }),
        fetchDocuments({ medicine: medicineFilter, sourceType: sourceFilter, limit: 200 }),
        fetchModelInfo(),
      ]);
      setDashboard(dashData);
      setDocuments(docsData);
      setModelInfo(mInfo);
    } catch (err) {
      setError(err.message || "Unable to connect to MedPulse API.");
    } finally {
      setLoading(false);
    }
  }, [medicineFilter, sourceFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleJumpToMedicine = (med) => {
    setMedicineFilter(med);
    setActiveTab("deepdive");
  };

  return (
    <div>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-icon">
              <Activity size={22} />
            </div>
            <div>
              <h1>
                MedPulse <span className="brand-pill">HCP Medicine Intelligence</span>
              </h1>
              <p>NLP &amp; ML Insights across Medical Articles &amp; Public Discussions</p>
            </div>
          </div>

          <div className="global-controls">
            <div className="control-group">
              <label htmlFor="med-select">Medicine</label>
              <select
                id="med-select"
                value={medicineFilter}
                onChange={(e) => setMedicineFilter(e.target.value)}
              >
                <option value="all">All Medicines</option>
                {(dashboard?.available_medicines || []).map((med) => (
                  <option key={med} value={med}>
                    {med}
                  </option>
                ))}
              </select>
            </div>

            <div className="control-group">
              <label htmlFor="source-select">Source</label>
              <select
                id="source-select"
                value={sourceFilter}
                onChange={(e) => setSourceFilter(e.target.value)}
              >
                <option value="all">All Sources</option>
                <option value="medical_article">Medical Articles (HCP)</option>
                <option value="public_discussion">Public Discussions</option>
              </select>
            </div>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={loadData}
              title="Refresh analytics"
            >
              <RefreshCw size={14} />
              Refresh
            </button>
          </div>
        </div>

        <nav className="tabs-bar">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                type="button"
                className={`tab-btn ${activeTab === tab.id ? "active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                <Icon size={16} />
                {tab.label}
              </button>
            );
          })}
        </nav>
      </header>

      <main className="container">
        {error && (
          <div className="alert alert-err" style={{ marginBottom: 18 }}>
            {error}
          </div>
        )}

        {loading && !dashboard ? (
          <div className="card" style={{ textAlign: "center", padding: 48 }}>
            Loading MedPulse Intelligence Engine...
          </div>
        ) : dashboard ? (
          <>
            {activeTab === "overview" && (
              <OverviewTab dashboard={dashboard} onSelectMedicine={handleJumpToMedicine} />
            )}
            {activeTab === "deepdive" && (
              <MedicineDeepDiveTab
                dashboard={dashboard}
                documents={documents}
                selectedMedicine={medicineFilter}
                onSelectMedicine={(med) => setMedicineFilter(med)}
              />
            )}
            {activeTab === "analyzer" && (
              <AnalyzerCollectorTab modelInfo={modelInfo} onDataUpdated={loadData} />
            )}
            {activeTab === "feed" && (
              <SourceFeedTab documents={documents} onDataUpdated={loadData} />
            )}
          </>
        ) : null}
      </main>
    </div>
  );
}
