// Maps an application status to a Badge variant for consistent colouring.
const STATUS_VARIANT = {
  "Applied": "outline",
  "Application Submitted": "outline",
  "Waiting": "warning",
  "HR Contacted": "warning",
  "Assessment Received": "warning",
  "Assessment Completed": "warning",
  "Technical Interview": "default",
  "Manager Interview": "default",
  "HR Interview": "default",
  "Final Interview": "default",
  "Offer Received": "success",
  "Selected": "success",
  "Rejected": "error",
  "Withdrawn": "secondary",
  "On Hold": "warning",
}

export function statusVariant(status) {
  return STATUS_VARIANT[status] || "secondary"
}
