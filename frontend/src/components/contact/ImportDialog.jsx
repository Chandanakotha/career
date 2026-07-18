// Import contacts from CSV/XLSX with a duplicate-handling strategy.
import { useState } from "react"
import { FileSpreadsheet, Loader2, UploadCloud } from "lucide-react"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { toast } from "@/components/ui/Toast"
import { contactService } from "@/services/contactService"
import { CONTACT_IMPORT_ACCEPT } from "@/constants/api"
import ImportSummaryCard from "./ImportSummaryCard"

const STRATEGIES = [
  { value: "skip", label: "Skip duplicates" },
  { value: "update", label: "Update existing" },
  { value: "replace", label: "Replace existing" },
]

export const ImportDialog = ({ open, onOpenChange, onImported }) => {
  const [file, setFile] = useState(null)
  const [strategy, setStrategy] = useState("skip")
  const [importing, setImporting] = useState(false)
  const [summary, setSummary] = useState(null)

  const reset = () => { setFile(null); setStrategy("skip"); setSummary(null) }

  const handleImport = async () => {
    if (!file) { toast.error("Choose a CSV or XLSX file."); return }
    const ext = file.name.split(".").pop()?.toLowerCase()
    if (!["csv", "xlsx"].includes(ext)) { toast.error("Only CSV and XLSX files are supported."); return }
    setImporting(true)
    try {
      const res = await contactService.import(file, strategy)
      setSummary(res.summary)
      toast.success(res.message || "Import complete.")
      onImported?.()
    } catch (err) {
      toast.error(err.message || "Import failed.")
    } finally {
      setImporting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => { if (!o) reset(); onOpenChange(o) }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Import Contacts</DialogTitle>
          <DialogDescription>Upload a CSV or Excel (.xlsx) file. Requires Name and Email columns.</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border bg-secondary/15 p-6 text-center hover:bg-secondary/25">
            {file ? <FileSpreadsheet className="h-6 w-6 text-primary" /> : <UploadCloud className="h-6 w-6 text-primary" />}
            <span className="text-xs text-muted-foreground/80">{file ? file.name : "Click to choose a CSV or XLSX file"}</span>
            <input type="file" accept={CONTACT_IMPORT_ACCEPT} className="hidden" onChange={(e) => { setFile(e.target.files?.[0] || null); setSummary(null) }} />
          </label>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-muted-foreground/80">Duplicate handling</label>
            <Select value={strategy} onValueChange={setStrategy}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                {STRATEGIES.map((s) => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>

          {summary && <ImportSummaryCard summary={summary} />}

          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => { reset(); onOpenChange(false) }} className="cursor-pointer">
              {summary ? "Done" : "Cancel"}
            </Button>
            <Button onClick={handleImport} disabled={!file || importing} className="cursor-pointer">
              {importing ? <><Loader2 className="h-4 w-4 animate-spin" /> Importing…</> : "Import"}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default ImportDialog
