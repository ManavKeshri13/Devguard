/* api.js — centralised fetch helpers */

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000';

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || `HTTP ${res.status}`);
  }
  return res.json();
}

// ── Global pipeline ─────────────────────────────────────────────────────────
export const fetchScan      = () => apiFetch('/api/scan');
export const fetchAnalyze   = () => apiFetch('/api/analyze');
export const fetchRecommend = () => apiFetch('/api/recommend');

export const triggerFix = (tools) =>
  apiFetch('/api/fix', {
    method: 'POST',
    body: JSON.stringify({ confirmed: true, tools }),
  });

// ── Projects CRUD ────────────────────────────────────────────────────────────
export const fetchProjects  = ()       => apiFetch('/api/projects');
export const addProject     = (path)   => apiFetch('/api/projects', {
  method: 'POST',
  body: JSON.stringify({ path }),
});
export const deleteProject  = (id)     => apiFetch(`/api/projects/${id}`, { method: 'DELETE' });
export const initProject    = (path)   => apiFetch('/api/projects/init', {
  method: 'POST',
  body: JSON.stringify({ path }),
});

// ── Project-scoped pipeline ──────────────────────────────────────────────────
export const fetchProjectRecommend = (id) => apiFetch(`/api/projects/${id}/recommend`);
export const triggerProjectFix     = (id, tools) =>
  apiFetch(`/api/projects/${id}/fix`, {
    method: 'POST',
    body: JSON.stringify({ confirmed: true, tools }),
  });
