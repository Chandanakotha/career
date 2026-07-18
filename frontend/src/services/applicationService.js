// Application Tracker API layer (Stage 10). Components call this service.
import { APPLICATION_ENDPOINTS } from "@/constants/api"

function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function handleJson(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data?.detail
    const error = new Error(
      typeof detail === "string" ? detail : "Something went wrong. Please try again."
    )
    error.status = response.status
    throw error
  }
  return data
}

export const applicationService = {
  // GET /api/applications — search / filter / sort / paginate.
  async list({ search, status, company, dateFrom, dateTo, sort, page, pageSize } = {}) {
    const url = new URL(APPLICATION_ENDPOINTS.base)
    if (search) url.searchParams.set("search", search)
    if (status && status !== "All") url.searchParams.set("status", status)
    if (company) url.searchParams.set("company", company)
    if (dateFrom) url.searchParams.set("date_from", dateFrom)
    if (dateTo) url.searchParams.set("date_to", dateTo)
    if (sort) url.searchParams.set("sort", sort)
    if (page) url.searchParams.set("page", page)
    if (pageSize) url.searchParams.set("page_size", pageSize)
    const response = await fetch(url.toString(), { headers: authHeaders() })
    return handleJson(response)
  },

  // GET /api/applications/{id}
  async get(id) {
    const response = await fetch(APPLICATION_ENDPOINTS.byId(id), { headers: authHeaders() })
    return handleJson(response)
  },

  // PUT /api/applications/{id} — update editable fields.
  async update(id, fields) {
    const response = await fetch(APPLICATION_ENDPOINTS.byId(id), {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(fields),
    })
    return handleJson(response)
  },

  // PATCH /api/applications/{id}/status
  async updateStatus(id, status) {
    const response = await fetch(APPLICATION_ENDPOINTS.status(id), {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ status }),
    })
    return handleJson(response)
  },

  // DELETE /api/applications/{id}
  async remove(id) {
    const response = await fetch(APPLICATION_ENDPOINTS.byId(id), {
      method: "DELETE",
      headers: authHeaders(),
    })
    return handleJson(response)
  },
}

export default applicationService
