// Shared metadata for the four ATS check categories: Passed / Warning / Failed /
// Information. Keeps colours, labels and icons consistent across the page.
import { CheckCircle2, AlertTriangle, XCircle, Info } from "lucide-react"

export const ATS_STATUS = {
  passed: {
    key: "passed",
    label: "Passed",
    icon: CheckCircle2,
    badgeVariant: "success",
    text: "text-success",
    bg: "bg-success/10",
    border: "border-success/20",
  },
  warning: {
    key: "warning",
    label: "Warning",
    icon: AlertTriangle,
    badgeVariant: "warning",
    text: "text-warning",
    bg: "bg-warning/10",
    border: "border-warning/20",
  },
  failed: {
    key: "failed",
    label: "Failed",
    icon: XCircle,
    badgeVariant: "error",
    text: "text-error",
    bg: "bg-error/10",
    border: "border-error/20",
  },
  information: {
    key: "information",
    label: "Information",
    icon: Info,
    badgeVariant: "secondary",
    text: "text-muted-foreground",
    bg: "bg-secondary",
    border: "border-border/50",
  },
}

// Order used for summary chips and the category filter.
export const STATUS_ORDER = ["passed", "warning", "failed", "information"]

export function statusMeta(status) {
  return ATS_STATUS[status] || ATS_STATUS.information
}
