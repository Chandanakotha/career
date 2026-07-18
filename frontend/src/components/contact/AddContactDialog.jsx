// Add a single contact.
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { contactService } from "@/services/contactService"
import ContactForm from "./ContactForm"

export const AddContactDialog = ({ open, onOpenChange, onCreated }) => {
  const handleSubmit = async (fields) => {
    try {
      const created = await contactService.create(fields)
      toast.success("Contact added.")
      onOpenChange(false)
      onCreated?.(created)
    } catch (err) {
      toast.error(err.message || "Failed to add contact.")
      throw err
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Add Contact</DialogTitle>
          <DialogDescription>Add a recruiter or company contact for future outreach.</DialogDescription>
        </DialogHeader>
        {open && <ContactForm onSubmit={handleSubmit} submitLabel="Add Contact" />}
      </DialogContent>
    </Dialog>
  )
}

export default AddContactDialog
