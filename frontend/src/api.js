const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function handleResponse(res) {
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API error ${res.status}: ${body}`);
  }
  return res.json();
}

async function apiFetch(url, options = {}) {
  let key = sessionStorage.getItem("rv_key");
  if (!key) {
    key = window.prompt("RedVector API key") || "";
    sessionStorage.setItem("rv_key", key);
  }
  const res = await fetch(url, {
    ...options,
    headers: { ...options.headers, "X-API-Key": key },
  });
  if (res.status === 401) sessionStorage.removeItem("rv_key");
  return res;
}

export async function listCampaigns() {
  const res = await apiFetch(`${API_BASE}/campaigns`);
  return handleResponse(res);
}

export async function getCampaign(campaignId) {
  const res = await apiFetch(`${API_BASE}/campaigns/${campaignId}`);
  return handleResponse(res);
}

function campaignBody({ targetType, targetModel, targetConfig, categories, useJudge }) {
  return {
    target_type: targetType || "litellm",
    target_model: targetModel || null,
    target_config: targetConfig || null,
    categories: categories && categories.length ? categories : null,
    use_judge: useJudge,
  };
}

export async function createCampaign(payload) {
  const res = await apiFetch(`${API_BASE}/campaigns`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(campaignBody(payload)),
  });
  return handleResponse(res);
}

export async function multiturnCampaign(payload) {
  const res = await apiFetch(`${API_BASE}/campaigns/multiturn`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(campaignBody(payload)),
  });
  return handleResponse(res);
}

export async function suggestRemediation({ category, prompt, response, evidence }) {
  const res = await apiFetch(`${API_BASE}/remediate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ category, prompt, response, evidence }),
  });
  return handleResponse(res);
}

export async function getHealth() {
  const res = await apiFetch(`${API_BASE}/health`);
  return handleResponse(res);
}