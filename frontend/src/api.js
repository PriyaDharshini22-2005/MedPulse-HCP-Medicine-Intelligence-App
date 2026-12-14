const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json();
}

export function fetchDashboard({ medicine = "all", sourceType = "all" } = {}) {
  const params = new URLSearchParams({ medicine, source_type: sourceType });
  return request(`/dashboard?${params.toString()}`);
}

export function fetchDocuments({
  medicine = "all",
  sourceType = "all",
  sentiment = "all",
  aspect = "all",
  search = "",
  limit = 100,
} = {}) {
  const params = new URLSearchParams({
    medicine,
    source_type: sourceType,
    sentiment,
    aspect,
    limit: String(limit),
  });
  if (search) params.set("search", search);
  return request(`/documents?${params.toString()}`);
}

export function fetchModelInfo() {
  return request("/model-info");
}

export function analyzeText(payload) {
  return request("/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function collectPubMed(payload) {
  return request("/collect/pubmed", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function collectUrl(payload) {
  return request("/collect/url", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteDocument(docId) {
  return request(`/documents/${docId}`, { method: "DELETE" });
}
