// Settings API layer (Stage 15). Components call this service — never fetch()
// directly.
//
// Every update sends *only* the fields being changed: the backend applies
// `exclude_unset`, so omitting a field leaves it alone. Sending a whole settings
// object back would let a stale section overwrite a fresh one.
import { SETTINGS_ENDPOINTS } from "@/constants/api"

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

function send(url, method, body) {
  return fetch(url, {
    method,
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).then(handleJson)
}

export const settingsService = {
  // GET /api/settings — the whole page in one call.
  overview: () => fetch(SETTINGS_ENDPOINTS.base, { headers: authHeaders() }).then(handleJson),

  // ---- Profile ----
  updateProfile: (fields) => send(SETTINGS_ENDPOINTS.profile, "PUT", fields),

  async uploadPhoto(file) {
    const form = new FormData()
    form.append("file", file)
    // No Content-Type: the browser must set the multipart boundary itself.
    const response = await fetch(SETTINGS_ENDPOINTS.photo, {
      method: "POST",
      headers: authHeaders(),
      body: form,
    })
    return handleJson(response)
  },

  deletePhoto: () => send(SETTINGS_ENDPOINTS.photo, "DELETE"),

  // The photo endpoint needs the bearer token, so it can't be a plain <img src>.
  // Callers own the returned object URL and must revoke it.
  async photoObjectUrl() {
    const response = await fetch(SETTINGS_ENDPOINTS.photo, { headers: authHeaders() })
    if (!response.ok) return null
    return URL.createObjectURL(await response.blob())
  },

  // ---- Account (email change) ----
  requestEmailChange: (newEmail, password) =>
    send(SETTINGS_ENDPOINTS.account, "PUT", { new_email: newEmail, password }),
  verifyEmailChange: (code) => send(SETTINGS_ENDPOINTS.accountVerify, "POST", { code }),
  cancelEmailChange: () => send(SETTINGS_ENDPOINTS.accountPending, "DELETE"),

  // ---- Security ----
  changePassword: (currentPassword, newPassword) =>
    send(SETTINGS_ENDPOINTS.password, "PUT", {
      current_password: currentPassword,
      new_password: newPassword,
    }),
  logoutAll: () => send(SETTINGS_ENDPOINTS.logoutAll, "POST"),

  // ---- Preferences & notifications ----
  updatePreferences: (fields) => send(SETTINGS_ENDPOINTS.preferences, "PUT", fields),
  updateNotifications: (preferences) =>
    send(SETTINGS_ENDPOINTS.notifications, "PUT", { preferences }),

  // ---- Data management ----
  async exportData() {
    const response = await fetch(SETTINGS_ENDPOINTS.export, {
      method: "POST",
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
    anchor.download = "career-account-data.json"
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(objectUrl)
  },

  deleteResource: (resource) => send(SETTINGS_ENDPOINTS.data(resource), "DELETE"),
  // DELETE /settings/account — same path as the email-change PUT, different verb.
  deleteAccount: (password) => send(SETTINGS_ENDPOINTS.account, "DELETE", { password }),
}

export default settingsService
