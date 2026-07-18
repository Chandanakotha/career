// ATS Compatibility API layer (Stage 6).
// Components call this service — never fetch() directly.
import { ATS_ENDPOINTS } from "@/constants/api"

function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function handleJson(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data?.detail
    const message =
      typeof detail === "string"
        ? detail
        : "Something went wrong while analyzing the resume. Please try again."
    const error = new Error(message)
    error.status = response.status
    throw error
  }
  return data
}

export const atsService = {
  // POST /api/ats/analyze
  // Analyzes a resume for ATS compatibility. Omitting resumeId analyzes the
  // active resume. Returns the structured report (no score).
  async analyze({ resumeId = null, force = true } = {}) {
    const response = await fetch(ATS_ENDPOINTS.analyze, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ resume_id: resumeId, force }),
    })
    return handleJson(response)
  },

  // POST /api/ats/score
  // Generates (and stores) a scored ATS report. Omitting resumeId scores the
  // active resume. `force` regenerates even if an up-to-date report exists.
  async score({ resumeId = null, force = false } = {}) {
    const response = await fetch(ATS_ENDPOINTS.score, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ resume_id: resumeId, force }),
    })
    return handleJson(response)
  },

  // GET /api/ats/report/{resumeId}
  // Returns the latest scored report, or throws a 404 error if none exists.
  async getReport(resumeId) {
    const response = await fetch(ATS_ENDPOINTS.report(resumeId), {
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // GET /api/ats/history/{resumeId} -> list of past report summaries.
  async getHistory(resumeId) {
    const response = await fetch(ATS_ENDPOINTS.history(resumeId), {
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // GET /api/ats/history/report/{reportId} -> one historical scored report.
  async getHistoryReport(reportId) {
    const response = await fetch(ATS_ENDPOINTS.historyReport(reportId), {
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // Download a report as a PDF. Pass a resumeId (latest) or reportId (specific).
  async downloadPdf({ resumeId = null, reportId = null, filename = "ATS Report.pdf" } = {}) {
    const url = reportId
      ? ATS_ENDPOINTS.historyReportPdf(reportId)
      : ATS_ENDPOINTS.reportPdf(resumeId)
    const response = await fetch(url, { headers: authHeaders() })
    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      throw new Error(
        typeof data?.detail === "string" ? data.detail : "Unable to download the report."
      )
    }
    const blob = await response.blob()
    const objectUrl = URL.createObjectURL(blob)
    const anchor = document.createElement("a")
    anchor.href = objectUrl
    anchor.download = filename
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(objectUrl)
  },
}

export default atsService
