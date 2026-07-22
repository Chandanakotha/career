// Central API configuration. All services derive their URLs from here.
export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

export const API_BASE = `${API_URL}/api`

export const RESUME_ENDPOINTS = {
  base: `${API_BASE}/resume`,
  upload: `${API_BASE}/resume/upload`,
  byId: (id) => `${API_BASE}/resume/${id}`,
  file: (id) => `${API_BASE}/resume/${id}/file`,
  active: (id) => `${API_BASE}/resume/${id}/active`,
  download: (id) => `${API_BASE}/resume/download/${id}`,
  preview: (id) => `${API_BASE}/resume/preview/${id}`,
}

// ATS Compatibility (Stage 6 analysis) + ATS Scoring & report (Stage 7).
export const ATS_ENDPOINTS = {
  analyze: `${API_BASE}/ats/analyze`,
  score: `${API_BASE}/ats/score`,
  report: (resumeId) => `${API_BASE}/ats/report/${resumeId}`,
  reportPdf: (resumeId) => `${API_BASE}/ats/report/${resumeId}/pdf`,
  history: (resumeId) => `${API_BASE}/ats/history/${resumeId}`,
  historyReport: (reportId) => `${API_BASE}/ats/history/report/${reportId}`,
  historyReportPdf: (reportId) => `${API_BASE}/ats/history/report/${reportId}/pdf`,
}

// JD Matching (Stage 8) — compare the active resume against multiple JDs.
export const JOB_ENDPOINTS = {
  base: `${API_BASE}/jobs`,
  upload: `${API_BASE}/jobs/upload`,
  match: `${API_BASE}/jobs/match`,
  byId: (id) => `${API_BASE}/jobs/${id}`,
}

// Application Tracker (Stage 10).
export const APPLICATION_ENDPOINTS = {
  base: `${API_BASE}/applications`,
  byId: (id) => `${API_BASE}/applications/${id}`,
  status: (id) => `${API_BASE}/applications/${id}/status`,
  search: `${API_BASE}/applications/search`,
}

// Application statuses (mirrors the backend taxonomy).
export const APPLICATION_STATUSES = [
  "Applied", "Application Submitted", "Waiting", "HR Contacted",
  "Assessment Received", "Assessment Completed", "Technical Interview",
  "Manager Interview", "HR Interview", "Final Interview", "Offer Received",
  "Selected", "Rejected", "Withdrawn", "On Hold",
]

// Filter groups shown in the application filter panel.
export const APPLICATION_FILTER_GROUPS = [
  "All", "Applied", "Waiting", "Assessment", "Interview", "Offer",
  "Selected", "Rejected", "Withdrawn", "On Hold",
]

// Contact Management (Stage 11).
export const CONTACT_ENDPOINTS = {
  base: `${API_BASE}/contacts`,
  byId: (id) => `${API_BASE}/contacts/${id}`,
  import: `${API_BASE}/contacts/import`,
  export: `${API_BASE}/contacts/export`,
  bulk: `${API_BASE}/contacts/bulk`,
}

export const CONTACT_STATUSES = ["Not Mailed", "Mailed", "Failed", "Invalid Email"]
export const CONTACT_FILTER_STATUSES = ["All", "Not Mailed", "Mailed", "Failed", "Invalid Email"]
export const CONTACT_IMPORT_ACCEPT = ".csv,.xlsx"

// Cold Email Campaign (Stage 12).
export const EMAIL_ENDPOINTS = {
  template: `${API_BASE}/email/template`,
  preview: `${API_BASE}/email/template/preview`,
  status: `${API_BASE}/email/status`,
  send: `${API_BASE}/email/send`,
  schedule: `${API_BASE}/email/schedule`,
  pause: `${API_BASE}/email/pause`,
  resume: `${API_BASE}/email/resume`,
  stop: `${API_BASE}/email/stop`,
  retry: `${API_BASE}/email/retry`,
  clear: `${API_BASE}/email/clear`,
  history: `${API_BASE}/email/history`,
  logs: `${API_BASE}/email/logs`,
}

// Gmail connection (send cold email from the user's own Gmail).
export const GMAIL_ENDPOINTS = {
  connect: `${API_BASE}/gmail/connect`,
  status: `${API_BASE}/gmail/status`,
  disconnect: `${API_BASE}/gmail/disconnect`,
}

// "Number of emails to send" choices for the bulk-send selector. null = all
// eligible contacts (up to the remaining daily limit).
export const BULK_SEND_OPTIONS = [
  { label: "10", value: 10 },
  { label: "25", value: 25 },
  { label: "50", value: 50 },
  { label: "100", value: 100 },
  { label: "All selected", value: null },
]

// Dashboard aggregation (Stage 13).
export const DASHBOARD_ENDPOINTS = {
  overview: `${API_BASE}/dashboard`,
  stats: `${API_BASE}/dashboard/stats`,
  activity: `${API_BASE}/dashboard/activity`,
  notifications: `${API_BASE}/dashboard/notifications`,
  search: `${API_BASE}/dashboard/search`,
}

// Analytics (Stage 14) — read-only insights over the other modules' data.
export const ANALYTICS_ENDPOINTS = {
  overview: `${API_BASE}/analytics`,
  ats: `${API_BASE}/analytics/ats`,
  jobs: `${API_BASE}/analytics/jobs`,
  applications: `${API_BASE}/analytics/applications`,
  emails: `${API_BASE}/analytics/emails`,
  trends: `${API_BASE}/analytics/trends`,
  insights: `${API_BASE}/analytics/insights`,
  export: `${API_BASE}/analytics/export`,
}

// Trend periods (mirrors TrendService.PERIODS).
export const ANALYTICS_PERIODS = ["daily", "weekly", "monthly", "yearly"]
export const ANALYTICS_DEFAULT_PERIOD = "monthly"

// Export formats (mirrors AnalyticsExportService.FORMATS).
export const ANALYTICS_EXPORT_FORMATS = [
  { value: "pdf", label: "PDF", description: "Formatted report for sharing or printing." },
  { value: "csv", label: "CSV", description: "Plain rows for spreadsheets or scripts." },
  { value: "xlsx", label: "Excel", description: "Workbook with metrics, insights and recommendations." },
]

// Score floors offered in the analytics filter drawer.
export const ANALYTICS_SCORE_FLOORS = [
  { value: "any", label: "Any score" },
  { value: "60", label: "60 and above" },
  { value: "70", label: "70 and above" },
  { value: "80", label: "80 and above" },
  { value: "90", label: "90 and above" },
]

// Settings & user preferences (Stage 15).
export const SETTINGS_ENDPOINTS = {
  base: `${API_BASE}/settings`,
  profile: `${API_BASE}/settings/profile`,
  photo: `${API_BASE}/settings/profile/photo`,
  account: `${API_BASE}/settings/account`,
  password: `${API_BASE}/settings/password`,
  logoutAll: `${API_BASE}/settings/logout-all`,
  preferences: `${API_BASE}/settings/preferences`,
  notifications: `${API_BASE}/settings/notifications`,
  export: `${API_BASE}/settings/export`,
  data: (resource) => `${API_BASE}/settings/data/${resource}`,
}

// Resume display orders (mirrors PreferenceService.RESUME_SORT_ORDERS).
export const RESUME_SORT_ORDERS = [
  { value: "newest", label: "Newest first" },
  { value: "oldest", label: "Oldest first" },
  { value: "name_az", label: "Name A–Z" },
  { value: "name_za", label: "Name Z–A" },
]

// Bulk-clearable data (mirrors AccountDeletionService.DELETABLE).
export const DELETABLE_RESOURCES = [
  {
    value: "ats-reports",
    label: "ATS reports",
    description: "Every stored ATS score and analysis. Your resumes are kept.",
  },
  {
    value: "job-descriptions",
    label: "Job descriptions",
    description: "All saved JDs and their match results. Your applications are kept.",
  },
  {
    value: "contacts",
    label: "Contacts",
    description: "Every outreach contact. Campaign history is kept.",
  },
]

// Profile photo constraints, mirrored from the backend for pre-validation.
export const AVATAR_ACCEPT = ".png,.jpg,.jpeg,.webp"
export const MAX_AVATAR_SIZE = 2 * 1024 * 1024 // 2 MB

export const EMAIL_VARIABLES = ["name", "company", "job_title"]
export const DAILY_LIMIT_OPTIONS = [20, 30, 50, 100, 200]

// Accepted job-description file types.
export const JD_ALLOWED_EXTENSIONS = ["txt", "pdf", "docx"]
export const JD_ACCEPT_ATTR = ".txt,.pdf,.docx"

// Upload constraints, mirrored from the backend for client-side pre-validation.
export const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10 MB
export const ALLOWED_EXTENSIONS = ["pdf", "docx"]
export const ALLOWED_MIME_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
]
export const ACCEPT_ATTR = ".pdf,.docx"
