// Coloured status badge for an application.
import { Badge } from "@/components/ui/Badge"
import { statusVariant } from "./statusMeta"

export const StatusBadge = ({ status }) => (
  <Badge variant={statusVariant(status)} className="whitespace-nowrap">{status}</Badge>
)

export default StatusBadge
