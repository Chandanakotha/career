// Dashboard API layer (Stage 13). Components call this service — never fetch()
// directly. The dashboard is read-only aggregation over the other modules.
import { DASHBOARD_ENDPOINTS } from "@/constants/api"

function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function handleJson(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data?.detail
    const error = new Error(
      typeof detail === "string" ? detail : "Unable to load the dashboard. Please try again."
    )
    error.status = response.status
    throw error
  }
  return data
}

function get(url) {
  return fetch(url, { headers: authHeaders() }).then(handleJson)
}

export const dashboardService = {
  // GET /api/dashboard — the full aggregated payload (one call).
  overview: () => get(DASHBOARD_ENDPOINTS.overview),

  // GET /api/dashboard/stats
  stats: () => get(DASHBOARD_ENDPOINTS.stats),

  // GET /api/dashboard/activity?limit=
  activity: (limit) => {
    const url = new URL(DASHBOARD_ENDPOINTS.activity)
    if (limit) url.searchParams.set("limit", limit)
    return get(url.toString())
  },

  // GET /api/dashboard/notifications
  notifications: () => get(DASHBOARD_ENDPOINTS.notifications),

  // GET /api/dashboard/search?q=
  search: (q) => {
    const url = new URL(DASHBOARD_ENDPOINTS.search)
    url.searchParams.set("q", q || "")
    return get(url.toString())
  },
}

export default dashboardService
