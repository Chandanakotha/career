// Stacked contact card for narrow screens.
import { Eye, Pencil, Trash2, Copy } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { Checkbox } from "@/components/ui/Checkbox"
import ContactStatusBadge from "./ContactStatusBadge"

export const ContactCard = ({ contact: c, selected, onToggle, onView, onEdit, onDelete, onCopyEmail }) => (
  <Card>
    <CardContent className="p-4">
      <div className="flex items-start gap-3">
        <Checkbox checked={selected} onCheckedChange={() => onToggle(c.id)} className="mt-1" aria-label={`Select ${c.name}`} />
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-2">
            <button type="button" onClick={() => onView(c)} className="truncate text-sm font-semibold text-foreground hover:text-primary text-left cursor-pointer">
              {c.name}
            </button>
            <ContactStatusBadge status={c.status} />
          </div>
          <p className="truncate text-xs text-muted-foreground/80">{c.email}</p>
          <p className="truncate text-[11px] text-muted-foreground/60">
            {[c.job_title, c.company].filter(Boolean).join(" · ") || "—"}
          </p>
          <div className="mt-2 flex items-center gap-1 border-t border-border/40 pt-2">
            <button type="button" onClick={() => onCopyEmail(c.email)} className="inline-flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground hover:bg-muted cursor-pointer" title="Copy email"><Copy className="h-3.5 w-3.5" /></button>
            <button type="button" onClick={() => onView(c)} className="inline-flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground hover:bg-muted cursor-pointer" title="View"><Eye className="h-3.5 w-3.5" /></button>
            <button type="button" onClick={() => onEdit(c)} className="inline-flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground hover:bg-muted cursor-pointer" title="Edit"><Pencil className="h-3.5 w-3.5" /></button>
            <button type="button" onClick={() => onDelete(c)} className="ml-auto inline-flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground hover:bg-error/10 hover:text-error cursor-pointer" title="Delete"><Trash2 className="h-3.5 w-3.5" /></button>
          </div>
        </div>
      </div>
    </CardContent>
  </Card>
)

export default ContactCard
