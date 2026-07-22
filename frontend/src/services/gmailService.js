// Gmail connection API layer. Cold emails are sent from the user's own Gmail.
import { GMAIL_ENDPOINTS } from "@/constants/api"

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

export const gmailService = {
  // Returns { authorization_url } — the frontend redirects the browser there.
  connect: () => fetch(GMAIL_ENDPOINTS.connect, { headers: authHeaders() }).then(handleJson),
  // Returns { connected, email, connected_at, configured }.
  status: () => fetch(GMAIL_ENDPOINTS.status, { headers: authHeaders() }).then(handleJson),
  disconnect: () =>
    fetch(GMAIL_ENDPOINTS.disconnect, { method: "DELETE", headers: authHeaders() }).then(handleJson),
}

export default gmailService
