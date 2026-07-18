// JD Matching API layer (Stage 8). Components call this service — never fetch()
// directly.
import { JOB_ENDPOINTS } from "@/constants/api"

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

export const jobService = {
  // POST /api/jobs/upload — paste text and/or a file (multipart).
  async upload({ jdText, file, companyName, jobTitle } = {}) {
    const formData = new FormData()
    if (file) formData.append("file", file)
    if (jdText) formData.append("jd_text", jdText)
    if (companyName) formData.append("company_name", companyName)
    if (jobTitle) formData.append("job_title", jobTitle)
    const response = await fetch(JOB_ENDPOINTS.upload, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    })
    return handleJson(response)
  },

  // POST /api/jobs/match — match the active resume against all (or given) JDs.
  async match(jdIds = null) {
    const response = await fetch(JOB_ENDPOINTS.match, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ jd_ids: jdIds }),
    })
    return handleJson(response)
  },

  // GET /api/jobs — search / sort / filter / paginate.
  async list({ search, sort, filter, page, pageSize } = {}) {
    const url = new URL(JOB_ENDPOINTS.base)
    if (search) url.searchParams.set("search", search)
    if (sort) url.searchParams.set("sort", sort)
    if (filter && filter !== "all") url.searchParams.set("filter", filter)
    if (page) url.searchParams.set("page", page)
    if (pageSize) url.searchParams.set("page_size", pageSize)
    const response = await fetch(url.toString(), { headers: authHeaders() })
    return handleJson(response)
  },

  // GET /api/jobs/{id}
  async get(id) {
    const response = await fetch(JOB_ENDPOINTS.byId(id), { headers: authHeaders() })
    return handleJson(response)
  },

  // GET /api/jobs/{id}/analysis — detailed single-JD analysis.
  async analysis(id) {
    const response = await fetch(`${JOB_ENDPOINTS.byId(id)}/analysis`, { headers: authHeaders() })
    return handleJson(response)
  },

  // POST /api/jobs/{id}/apply — mark as applied.
  async apply(id) {
    const response = await fetch(`${JOB_ENDPOINTS.byId(id)}/apply`, {
      method: "POST",
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // DELETE /api/jobs/{id}/apply — unmark applied.
  async unapply(id) {
    const response = await fetch(`${JOB_ENDPOINTS.byId(id)}/apply`, {
      method: "DELETE",
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // DELETE /api/jobs/{id}
  async remove(id) {
    const response = await fetch(JOB_ENDPOINTS.byId(id), {
      method: "DELETE",
      headers: authHeaders(),
    })
    return handleJson(response)
  },
}

export default jobService
