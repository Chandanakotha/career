// Coloured badge for a contact's mailing status.
import { Badge } from "@/components/ui/Badge"

const VARIANT = {
  "Not Mailed": "outline",
  "Mailed": "success",
  "Failed": "error",
  "Invalid Email": "warning",
}

export const ContactStatusBadge = ({ status }) => (
  <Badge variant={VARIANT[status] || "secondary"} className="whitespace-nowrap">{status}</Badge>
)

export default ContactStatusBadge
