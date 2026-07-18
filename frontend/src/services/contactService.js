// Contact Management API layer (Stage 11). Components call this service.
import { CONTACT_ENDPOINTS } from "@/constants/api"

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

function buildQuery(params = {}) {
  const url = new URL(CONTACT_ENDPOINTS.base)
  const map = {
    search: params.search, status: params.status, company: params.company,
    job_title: params.jobTitle, date_from: params.dateFrom, date_to: params.dateTo,
    sort: params.sort, page: params.page, page_size: params.pageSize,
  }
  for (const [k, v] of Object.entries(map)) {
    if (v && !(k === "status" && v === "All")) url.searchParams.set(k, v)
  }
  return url
}

export const contactService = {
  async list(params) {
    const response = await fetch(buildQuery(params).toString(), { headers: authHeaders() })
    return handleJson(response)
  },

  async get(id) {
    const response = await fetch(CONTACT_ENDPOINTS.byId(id), { headers: authHeaders() })
    return handleJson(response)
  },

  async create(fields) {
    const response = await fetch(CONTACT_ENDPOINTS.base, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(fields),
    })
    return handleJson(response)
  },

  async update(id, fields) {
    const response = await fetch(CONTACT_ENDPOINTS.byId(id), {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(fields),
    })
    return handleJson(response)
  },

  async remove(id) {
    const response = await fetch(CONTACT_ENDPOINTS.byId(id), {
      method: "DELETE",
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // POST /contacts/import (multipart)
  async import(file, strategy = "skip") {
    const formData = new FormData()
    formData.append("file", file)
    formData.append("strategy", strategy)
    const response = await fetch(CONTACT_ENDPOINTS.import, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    })
    return handleJson(response)
  },

  // POST /contacts/bulk — action: "delete" | "status"
  async bulk(action, ids, status) {
    const response = await fetch(CONTACT_ENDPOINTS.bulk, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ action, ids, status }),
    })
    return handleJson(response)
  },

  // GET /contacts/export -> triggers a file download.
  async export({ format = "csv", ids = null, ...filters } = {}) {
    const url = new URL(CONTACT_ENDPOINTS.export)
    url.searchParams.set("format", format)
    if (ids && ids.length) url.searchParams.set("ids", ids.join(","))
    if (filters.search) url.searchParams.set("search", filters.search)
    if (filters.status && filters.status !== "All") url.searchParams.set("status", filters.status)
    const response = await fetch(url.toString(), { headers: authHeaders() })
    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      throw new Error(typeof data?.detail === "string" ? data.detail : "Export failed.")
    }
    const blob = await response.blob()
    const objectUrl = URL.createObjectURL(blob)
    const anchor = document.createElement("a")
    anchor.href = objectUrl
    anchor.download = `contacts.${format}`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(objectUrl)
  },
}

export default contactService
