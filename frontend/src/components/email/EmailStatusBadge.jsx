// Badge for a log/campaign status.
import { Badge } from "@/components/ui/Badge"

const VARIANT = {
  sent: "success",
  failed: "error",
  running: "default",
  paused: "warning",
  stopped: "secondary",
  completed: "success",
}

export const EmailStatusBadge = ({ status }) => (
  <Badge variant={VARIANT[status] || "secondary"} className="whitespace-nowrap capitalize">{status}</Badge>
)

export default EmailStatusBadge
