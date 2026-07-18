// Contact table with row selection. Columns: (select), Name, Email, Job Title,
// Company, Status, Imported, Actions.
import { Eye, Pencil, Trash2, Copy, Link as Link2 } from "lucide-react"
import {
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "@/components/ui/Table"
import { Checkbox } from "@/components/ui/Checkbox"
import { formatDate } from "@/lib/helpers"
import ContactStatusBadge from "./ContactStatusBadge"

function IconButton({ title, onClick, children, danger, disabled }) {
  return (
    <button
      type="button"
      title={title}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground transition-colors ${
        disabled ? "opacity-30" : "cursor-pointer"
      } ${danger ? "hover:bg-error/10 hover:text-error" : "hover:bg-muted hover:text-foreground"}`}
    >
      {children}
    </button>
  )
}

export const ContactTable = ({
  contacts, selected, onToggle, onToggleAll, onView, onEdit, onDelete, onCopyEmail, onCopyLinkedin,
}) => {
  const pageIds = contacts.map((c) => c.id)
  const allSelected = pageIds.length > 0 && pageIds.every((id) => selected.has(id))

  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <div className="w-full overflow-x-auto">
        <Table className="min-w-[880px]">
          <TableHeader>
            <TableRow>
              <TableHead className="w-8">
                <Checkbox checked={allSelected} onCheckedChange={(v) => onToggleAll(pageIds, !!v)} aria-label="Select all" />
              </TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Job Title</TableHead>
              <TableHead>Company</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Imported</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {contacts.map((c) => (
              <TableRow key={c.id} data-state={selected.has(c.id) ? "selected" : undefined}>
                <TableCell>
                  <Checkbox checked={selected.has(c.id)} onCheckedChange={() => onToggle(c.id)} aria-label={`Select ${c.name}`} />
                </TableCell>
                <TableCell>
                  <button type="button" onClick={() => onView(c)} className="max-w-[150px] truncate font-medium text-foreground hover:text-primary text-left cursor-pointer block" title={c.name}>
                    {c.name}
                  </button>
                </TableCell>
                <TableCell className="text-muted-foreground max-w-[180px] truncate" title={c.email}>{c.email}</TableCell>
                <TableCell className="text-foreground/90 max-w-[140px] truncate" title={c.job_title}>{c.job_title || "—"}</TableCell>
                <TableCell className="text-foreground/90 max-w-[140px] truncate" title={c.company}>{c.company || "—"}</TableCell>
                <TableCell><ContactStatusBadge status={c.status} /></TableCell>
                <TableCell className="text-muted-foreground whitespace-nowrap">{formatDate(c.imported_date)}</TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-0.5">
                    <IconButton title="Copy email" onClick={() => onCopyEmail(c.email)}><Copy className="h-4 w-4" /></IconButton>
                    <IconButton title="Copy LinkedIn" onClick={() => onCopyLinkedin(c.linkedin)} disabled={!c.linkedin}><Link2 className="h-4 w-4" /></IconButton>
                    <IconButton title="View" onClick={() => onView(c)}><Eye className="h-4 w-4" /></IconButton>
                    <IconButton title="Edit" onClick={() => onEdit(c)}><Pencil className="h-4 w-4" /></IconButton>
                    <IconButton title="Delete" onClick={() => onDelete(c)} danger><Trash2 className="h-4 w-4" /></IconButton>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

export default ContactTable
