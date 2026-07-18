import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Plus, Upload, Download, Search, Send } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import EmptyState from "@/components/common/EmptyState"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Pagination, PaginationContent, PaginationItem, PaginationPrevious, PaginationNext,
} from "@/components/ui/Pagination"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { useContacts } from "@/hooks/useContacts"
import { contactService } from "@/services/contactService"
import ContactSummaryCards from "@/components/contact/ContactSummaryCards"
import ContactFilterPanel from "@/components/contact/ContactFilterPanel"
import ContactTable from "@/components/contact/ContactTable"
import ContactCard from "@/components/contact/ContactCard"
import BulkActionToolbar from "@/components/contact/BulkActionToolbar"
import AddContactDialog from "@/components/contact/AddContactDialog"
import ImportDialog from "@/components/contact/ImportDialog"
import ContactDetailsDialog from "@/components/contact/ContactDetailsDialog"

export const ColdEmails = () => {
  const navigate = useNavigate()
  const {
    contacts, summary, total, totalPages, loading, error,
    search, status, sort, page,
    setSearch, setStatus, setSort, setPage, refresh,
    selected, toggleSelect, toggleSelectAll, clearSelection,
  } = useContacts()

  const [addOpen, setAddOpen] = useState(false)
  const [importOpen, setImportOpen] = useState(false)
  const [detailsTarget, setDetailsTarget] = useState(null)
  const [detailsEdit, setDetailsEdit] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const selectedIds = [...selected]

  const copy = async (value, label) => {
    if (!value) { toast.error(`No ${label} to copy.`); return }
    try { await navigator.clipboard.writeText(value); toast.success(`${label} copied.`) }
    catch { toast.error(`Couldn't copy ${label}.`) }
  }

  const openView = (c) => { setDetailsEdit(false); setDetailsTarget(c) }
  const openEdit = (c) => { setDetailsEdit(true); setDetailsTarget(c) }

  const handleConfirmDelete = async () => {
    const target = deleteTarget
    setDeleteTarget(null)
    try {
      await contactService.remove(target.id)
      toast.success("Contact deleted.")
      await refresh()
    } catch (err) {
      toast.error(err.message || "Failed to delete contact.")
    }
  }

  const bulkStatus = async (newStatus) => {
    try {
      const res = await contactService.bulk("status", selectedIds, newStatus)
      toast.success(res.message)
      clearSelection()
      await refresh()
    } catch (err) {
      toast.error(err.message || "Bulk update failed.")
    }
  }

  const bulkDelete = async () => {
    try {
      const res = await contactService.bulk("delete", selectedIds)
      toast.success(res.message)
      clearSelection()
      await refresh()
    } catch (err) {
      toast.error(err.message || "Bulk delete failed.")
    }
  }

  const bulkExport = async () => {
    try {
      await contactService.export({ format: "csv", ids: selectedIds })
      toast.success("Exported selected contacts.")
    } catch (err) {
      toast.error(err.message || "Export failed.")
    }
  }

  const exportAll = async (format) => {
    try {
      await contactService.export({ format, search, status })
      toast.success(`Exported contacts as ${format.toUpperCase()}.`)
    } catch (err) {
      toast.error(err.message || "Export failed.")
    }
  }

  const isFiltering = search.trim() || status !== "All"
  const showEmpty = !loading && !error && total === 0 && !isFiltering

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Contact Management"
        description="Import, organize, and prepare recruiter & company contacts for outreach."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Contacts" }]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/cold-emails/campaign")} className="cursor-pointer">
          <Send className="h-3.5 w-3.5" /> Campaign
        </Button>
        <Button variant="outline" size="sm" onClick={() => exportAll("csv")} className="cursor-pointer">
          <Download className="h-3.5 w-3.5" /> Export
        </Button>
        <Button variant="outline" size="sm" onClick={() => setImportOpen(true)} className="cursor-pointer">
          <Upload className="h-3.5 w-3.5" /> Import
        </Button>
        <Button size="sm" onClick={() => setAddOpen(true)} className="cursor-pointer">
          <Plus className="h-3.5 w-3.5" /> Add Contact
        </Button>
      </PageHeader>

      <ContactSummaryCards summary={summary} />

      {error ? (
        <ErrorState title="Couldn't load contacts" message={error} onRetry={refresh} />
      ) : showEmpty ? (
        <EmptyState
          title="No Contacts Yet"
          description="Add a contact or import a CSV/Excel file to start building your outreach list."
          type="emails"
          actionText="Import Contacts"
          onAction={() => setImportOpen(true)}
        />
      ) : (
        <>
          <div className="space-y-3">
            <div className="relative max-w-sm">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground/60" />
              <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, email, company, title…" className="pl-9" aria-label="Search contacts" />
            </div>
            <ContactFilterPanel status={status} onStatusChange={setStatus} sort={sort} onSortChange={setSort} />
          </div>

          <BulkActionToolbar
            count={selected.size}
            onStatus={bulkStatus}
            onExport={bulkExport}
            onDelete={bulkDelete}
            onClear={clearSelection}
          />

          {loading ? (
            <TableSkeleton />
          ) : contacts.length === 0 ? (
            <EmptyState title="No Matching Contacts" description="No contacts match your search or filters." type="emails" />
          ) : (
            <>
              <p className="text-xs text-muted-foreground">{total} contact{total === 1 ? "" : "s"}</p>

              <div className="hidden md:block">
                <ContactTable
                  contacts={contacts}
                  selected={selected}
                  onToggle={toggleSelect}
                  onToggleAll={toggleSelectAll}
                  onView={openView}
                  onEdit={openEdit}
                  onDelete={setDeleteTarget}
                  onCopyEmail={(v) => copy(v, "Email")}
                  onCopyLinkedin={(v) => copy(v, "LinkedIn")}
                />
              </div>
              <div className="grid gap-3 md:hidden">
                {contacts.map((c) => (
                  <ContactCard
                    key={c.id}
                    contact={c}
                    selected={selected.has(c.id)}
                    onToggle={toggleSelect}
                    onView={openView}
                    onEdit={openEdit}
                    onDelete={setDeleteTarget}
                    onCopyEmail={(v) => copy(v, "Email")}
                  />
                ))}
              </div>

              {totalPages > 1 && (
                <Pagination className="justify-end">
                  <PaginationContent>
                    <PaginationItem>
                      <PaginationPrevious onClick={() => setPage(Math.max(1, page - 1))} className={page <= 1 ? "pointer-events-none opacity-50" : "cursor-pointer"} />
                    </PaginationItem>
                    <PaginationItem>
                      <span className="px-3 text-xs text-muted-foreground">Page {page} of {totalPages}</span>
                    </PaginationItem>
                    <PaginationItem>
                      <PaginationNext onClick={() => setPage(Math.min(totalPages, page + 1))} className={page >= totalPages ? "pointer-events-none opacity-50" : "cursor-pointer"} />
                    </PaginationItem>
                  </PaginationContent>
                </Pagination>
              )}
            </>
          )}
        </>
      )}

      <AddContactDialog open={addOpen} onOpenChange={setAddOpen} onCreated={refresh} />
      <ImportDialog open={importOpen} onOpenChange={setImportOpen} onImported={refresh} />
      <ContactDetailsDialog
        open={!!detailsTarget}
        contact={detailsTarget}
        startInEdit={detailsEdit}
        onOpenChange={(open) => !open && setDetailsTarget(null)}
        onUpdated={(updated) => { setDetailsTarget(updated); refresh() }}
      />

      <Dialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete contact?</DialogTitle>
            <DialogDescription>"{deleteTarget?.name}" ({deleteTarget?.email}) will be permanently removed.</DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)} className="cursor-pointer">Cancel</Button>
            <Button variant="destructive" onClick={handleConfirmDelete} className="cursor-pointer">Delete</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function TableSkeleton() {
  return (
    <div className="rounded-lg border border-border bg-card divide-y divide-border/40">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 p-4">
          <Skeleton className="h-4 w-4 rounded" />
          <div className="flex-1 space-y-2"><Skeleton className="h-3.5 w-1/3" /><Skeleton className="h-3 w-1/4" /></div>
          <Skeleton className="h-6 w-20 rounded-full" />
          <Skeleton className="h-8 w-8 rounded-md" />
        </div>
      ))}
    </div>
  )
}

export default ColdEmails
