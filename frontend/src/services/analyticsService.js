// Analytics API layer (Stage 14). Components call this service — never fetch()
// directly. Analytics is read-only aggregation over the other modules, so every
// call is a GET and the same filter object is accepted everywhere: one filter
// set updates every section consistently.
import { ANALYTICS_ENDPOINTS } from "@/constants/api"
import { isUnset } from "@/lib/analyticsFilters"

function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function handleJson(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data?.detail
    const error = new Error(
      typeof detail === "string" ? detail : "Unable to load your analytics. Please try again."
    )
    error.status = response.status
    throw error
  }
  return data
}

// Only send filters the user actually set — "All"/"any"/empty means "no filter",
// and the backend treats an absent param as unfiltered.
function withFilters(endpoint, filters = {}, extra = {}) {
  const url = new URL(endpoint)
  Object.entries({ ...filters, ...extra }).forEach(([key, value]) => {
    if (!isUnset(value)) url.searchParams.set(key, value)
  })
  return url.toString()
}

function get(url) {
  return fetch(url, { headers: authHeaders() }).then(handleJson)
}

export const analyticsService = {
  // GET /api/analytics — the full payload (sections, performance, trends,
  // insights, recommendations, comparison) in a single call.
  overview: (filters, period) => get(withFilters(ANALYTICS_ENDPOINTS.overview, filters, { period })),

  // Section endpoints — used when only one card needs refreshing.
  ats: (filters) => get(withFilters(ANALYTICS_ENDPOINTS.ats, filters)),
  jobs: (filters) => get(withFilters(ANALYTICS_ENDPOINTS.jobs, filters)),
  applications: (filters) => get(withFilters(ANALYTICS_ENDPOINTS.applications, filters)),
  emails: (filters) => get(withFilters(ANALYTICS_ENDPOINTS.emails, filters)),

  // GET /api/analytics/trends?period=daily|weekly|monthly|yearly
  trends: (filters, period) => get(withFilters(ANALYTICS_ENDPOINTS.trends, filters, { period })),

  // GET /api/analytics/insights
  insights: (filters) => get(withFilters(ANALYTICS_ENDPOINTS.insights, filters)),

  // GET /api/analytics/export -> triggers a file download (csv | xlsx | pdf).
  async export({ format = "pdf", ...filters } = {}) {
    const response = await fetch(withFilters(ANALYTICS_ENDPOINTS.export, filters, { format }), {
      headers: authHeaders(),
    })
    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      throw new Error(
        typeof data?.detail === "string" ? data.detail : "Export failed. Please try again."
      )
    }
    const blob = await response.blob()
    const objectUrl = URL.createObjectURL(blob)
    const anchor = document.createElement("a")
    anchor.href = objectUrl
    anchor.download = `career-analytics.${format}`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(objectUrl)
  },
}

export default analyticsService
