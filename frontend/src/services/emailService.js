// Cold Email Campaign API layer (Stage 12). Components call this service.
import { EMAIL_ENDPOINTS } from "@/constants/api"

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

function get(url) {
  return fetch(url, { headers: authHeaders() }).then(handleJson)
}

function post(url, body) {
  return fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: body ? JSON.stringify(body) : undefined,
  }).then(handleJson)
}

export const emailService = {
  getTemplate: () => get(EMAIL_ENDPOINTS.template),
  saveTemplate: (fields) =>
    fetch(EMAIL_ENDPOINTS.template, {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify(fields),
    }).then(handleJson),
  preview: () => get(EMAIL_ENDPOINTS.preview),
  status: () => get(EMAIL_ENDPOINTS.status),
  // limit = "number of emails to send" (null/undefined => up to daily limit).
  send: (limit = null) => post(EMAIL_ENDPOINTS.send, limit != null ? { limit } : {}),
  updateSchedule: (config) => post(EMAIL_ENDPOINTS.schedule, config),
  pause: () => post(EMAIL_ENDPOINTS.pause),
  resume: () => post(EMAIL_ENDPOINTS.resume),
  stop: () => post(EMAIL_ENDPOINTS.stop),
  retry: (mode = "all", ids = null) => post(EMAIL_ENDPOINTS.retry, { mode, ids }),
  clear: () => post(EMAIL_ENDPOINTS.clear),
  history: (page = 1) => get(`${EMAIL_ENDPOINTS.history}?page=${page}`),
  logs: ({ status, page = 1 } = {}) => {
    const url = new URL(EMAIL_ENDPOINTS.logs)
    if (status) url.searchParams.set("status", status)
    url.searchParams.set("page", page)
    return get(url.toString())
  },
}

export default emailService
