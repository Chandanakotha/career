// Export dialog. Downloads the analytics report in the chosen format, honouring
// the filters currently applied to the page so the export matches what the user
// is looking at. Export failures surface as a toast — the dialog stays open so
// the user can retry or pick another format.
import { useState } from "react"
import { Download, FileText, FileSpreadsheet, FileType, Loader2 } from "lucide-react"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { analyticsService } from "@/services/analyticsService"
import { ANALYTICS_EXPORT_FORMATS } from "@/constants/api"
import { cn } from "@/lib/utils"

const ICONS = { pdf: FileType, csv: FileText, xlsx: FileSpreadsheet }

export const ExportDialog = ({ filters = {}, disabled }) => {
  const [open, setOpen] = useState(false)
  const [format, setFormat] = useState("pdf")
  const [busy, setBusy] = useState(false)

  const handleExport = async () => {
    setBusy(true)
    try {
      await analyticsService.export({ format, ...filters })
      toast.success(`Analytics exported as ${format.toUpperCase()}.`)
      setOpen(false)
    } catch (err) {
      toast.error(err?.message || "Export failed. Please try again.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" disabled={disabled} className="cursor-pointer">
          <Download className="mr-1.5 h-3.5 w-3.5" />
          Export
        </Button>
      </DialogTrigger>

      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle className="text-sm">Export analytics</DialogTitle>
          <DialogDescription className="text-xs">
            Your current filters are applied to the export.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-2 py-1">
          {ANALYTICS_EXPORT_FORMATS.map((f) => {
            const Icon = ICONS[f.value] || FileText
            const selected = format === f.value
            return (
              <button
                key={f.value}
                type="button"
                onClick={() => setFormat(f.value)}
                aria-pressed={selected}
                className={cn(
                  "flex w-full items-center gap-3 rounded-lg border p-3 text-left transition-colors cursor-pointer",
                  selected
                    ? "border-primary/40 bg-primary/5"
                    : "border-border/80 hover:border-primary/25 hover:bg-muted/50"
                )}
              >
                <div
                  className={cn(
                    "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border",
                    selected
                      ? "border-primary/20 bg-primary/10 text-primary"
                      : "border-border/60 bg-secondary text-muted-foreground"
                  )}
                >
                  <Icon className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <p className="text-xs font-bold text-foreground">{f.label}</p>
                  <p className="text-[10px] leading-relaxed text-muted-foreground/80">{f.description}</p>
                </div>
              </button>
            )
          })}
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button variant="ghost" onClick={() => setOpen(false)} disabled={busy} className="cursor-pointer">
            Cancel
          </Button>
          <Button onClick={handleExport} disabled={busy} className="cursor-pointer">
            {busy ? (
              <>
                <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                Exporting…
              </>
            ) : (
              <>
                <Download className="mr-1.5 h-3.5 w-3.5" />
                Download
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default ExportDialog
