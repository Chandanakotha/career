// Small, framework-agnostic formatting helpers shared across the app.

/** Format a byte count as a human-readable size, e.g. 1536 -> "1.5 KB". */
export function formatFileSize(bytes) {
  if (bytes == null || isNaN(bytes)) return "—"
  if (bytes === 0) return "0 B"
  const units = ["B", "KB", "MB", "GB"]
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  const value = bytes / Math.pow(1024, i)
  return `${value.toFixed(value >= 10 || i === 0 ? 0 : 1)} ${units[i]}`
}

/** Format an ISO date string as "Jul 10, 2026". */
export function formatDate(dateString) {
  if (!dateString) return "—"
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return "—"
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  })
}

/** Format an ISO date string with time, e.g. "Jul 10, 2026, 3:26 PM". */
export function formatDateTime(dateString) {
  if (!dateString) return "—"
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return "—"
  return date.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  })
}

/** Uppercase label for a file type/extension, e.g. "pdf" -> "PDF". */
export function fileTypeLabel(fileType) {
  return (fileType || "").toUpperCase()
}

/** Relative time from an ISO date string, e.g. "2 hours ago". */
export function timeAgo(dateString) {
  if (!dateString) return "—"
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return "—"
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000)
  if (seconds < 45) return "just now"
  const units = [
    ["year", 31536000],
    ["month", 2592000],
    ["week", 604800],
    ["day", 86400],
    ["hour", 3600],
    ["minute", 60],
  ]
  for (const [name, secs] of units) {
    const value = Math.floor(seconds / secs)
    if (value >= 1) return `${value} ${name}${value > 1 ? "s" : ""} ago`
  }
  return "just now"
}
