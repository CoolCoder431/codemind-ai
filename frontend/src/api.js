const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function apiRequest(endpoint, options = {}) {
  const headers = { ...options.headers };
  const hasBody = options.body !== undefined && options.body !== null;

  if (hasBody && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_BASE_URL}. Check that FastAPI is running and CORS is configured.`);
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message = typeof data === "object" && data !== null
      ? data.detail || data.message || `Request failed (${response.status})`
      : data || `Request failed (${response.status})`;
    throw new Error(message);
  }

  return data;
}

export const api = {
  listRepositories: () => apiRequest("/repositories/"),
  createRepository: (payload) => apiRequest("/repositories/", {
    method: "POST",
    body: JSON.stringify(payload),
  }),
  getRepository: (id) => apiRequest(`/repositories/${id}`),
  ingestRepository: (id) => apiRequest(`/repositories/${id}/ingest`, { method: "POST" }),
  askRepository: (id, question, limit = 5) => apiRequest(`/repositories/${id}/ask`, {
    method: "POST",
    body: JSON.stringify({ question, limit }),
  }),
  getAnalysis: (id) => apiRequest(`/repositories/${id}/analysis`),
  getFileImpact: (id, path) => apiRequest(`/repositories/${id}/impact/file?path=${encodeURIComponent(path)}`),
  getFunctionImpact: (id, functionId) => apiRequest(`/repositories/${id}/impact/function?function_id=${encodeURIComponent(functionId)}`),
  traceFunction: (id, functionId, maxDepth = 5, maxNodes = 100) =>
    apiRequest(`/repositories/${id}/trace/function?function_id=${encodeURIComponent(functionId)}&max_depth=${maxDepth}&max_nodes=${maxNodes}`),
};
