// Contact details panel — view all stored info and edit it (incl. notes/status).
import { useState } from "react"
import { Mail, Building2, Briefcase, Phone, Link as Link2, CalendarDays, Copy } from "lucide-react"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { formatDate } from "@/lib/helpers"
import { contactService } from "@/services/contactService"
import ContactStatusBadge from "./ContactStatusBadge"
import ContactForm from "./ContactForm"

function Row({ icon: Icon, label, value, onCopy }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <Icon className="h-3.5 w-3.5 shrink-0 text-muted-foreground/70" />
      <span className="text-muted-foreground/70">{label}:</span>
      <span className="flex-1 truncate text-foreground">{value || "—"}</span>
      {value && onCopy && (
        <button type="button" onClick={onCopy} className="text-muted-foreground/60 hover:text-foreground cursor-pointer" title="Copy">
          <Copy className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  )
}

export const ContactDetailsDialog = ({ open, contact, startInEdit = false, onOpenChange, onUpdated }) => {
  const [editing, setEditing] = useState(startInEdit)

  // Reset edit mode when a different contact opens (adjust state during render).
  const [prev, setPrev] = useState(contact?.id)
  if (contact?.id !== prev) { setPrev(contact?.id); setEditing(startInEdit) }

  if (!contact) return null

  const copy = (value) => async () => {
    try { await navigator.clipboard.writeText(value); toast.success("Copied.") }
    catch { toast.error("Couldn't copy.") }
  }

  const handleSave = async (fields) => {
    try {
      const updated = await contactService.update(contact.id, fields)
      toast.success("Contact updated.")
      setEditing(false)
      onUpdated?.(updated)
    } catch (err) {
      toast.error(err.message || "Failed to update contact.")
      throw err
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            {contact.name} <ContactStatusBadge status={contact.status} />
          </DialogTitle>
          <DialogDescription>{contact.job_title || "—"}{contact.company ? ` · ${contact.company}` : ""}</DialogDescription>
        </DialogHeader>

        {editing ? (
          <ContactForm initial={contact} onSubmit={handleSave} submitLabel="Save Changes" />
        ) : (
          <div className="space-y-2.5">
            <Row icon={Mail} label="Email" value={contact.email} onCopy={copy(contact.email)} />
            <Row icon={Briefcase} label="Job Title" value={contact.job_title} />
            <Row icon={Building2} label="Company" value={contact.company} />
            <Row icon={Phone} label="Phone" value={contact.phone} onCopy={contact.phone ? copy(contact.phone) : undefined} />
            <Row icon={Link2} label="LinkedIn" value={contact.linkedin} onCopy={contact.linkedin ? copy(contact.linkedin) : undefined} />
            <Row icon={CalendarDays} label="Imported" value={formatDate(contact.imported_date)} />
            {contact.notes && (
              <div className="rounded-md border border-border/50 bg-secondary/20 p-2.5">
                <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">Notes</p>
                <p className="text-xs text-foreground/90 whitespace-pre-wrap">{contact.notes}</p>
              </div>
            )}
            <div className="flex justify-end pt-1">
              <Button size="sm" onClick={() => setEditing(true)} className="cursor-pointer">Edit</Button>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

export default ContactDetailsDialog
