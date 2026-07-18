// Data Management: export everything, clear individual data sets, or delete the
// account. Every destructive action confirms first and says what it will remove
// — including what it will *keep*, which is usually the thing people worry about.
import { useState } from "react"
import { Database, Download, Trash2, Loader2, AlertTriangle } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import ConfirmationDialog from "@/components/common/ConfirmationDialog"
import DeleteAccountDialog from "@/components/settings/DeleteAccountDialog"
import { Button } from "@/components/ui/Button"
import { Separator } from "@/components/ui/Separator"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"
import { DELETABLE_RESOURCES } from "@/constants/api"

export const DataManagementSection = ({ data = {}, onChanged, onDeleted }) => {
  const [exporting, setExporting] = useState(false)
  const [clearing, setClearing] = useState(null)
  const [pendingResource, setPendingResource] = useState(null)
  const [deleteOpen, setDeleteOpen] = useState(false)

  const exportData = async () => {
    setExporting(true)
    try {
      await settingsService.exportData()
      toast.success("Your data has been downloaded.")
    } catch (err) {
      toast.error(err?.message || "Export failed. Please try again.")
    } finally {
      setExporting(false)
    }
  }

  const clear = async (resource) => {
    setClearing(resource.value)
    try {
      const result = await settingsService.deleteResource(resource.value)
      toast.success(result?.message || `${resource.label} deleted.`)
      onChanged?.()
    } catch (err) {
      toast.error(err?.message || `Couldn't delete your ${resource.label.toLowerCase()}.`)
    } finally {
      setClearing(null)
    }
  }

  return (
    <>
      <SettingsCard
        id="data"
        icon={Database}
        title="Data Management"
        description="Download or remove the data held for your account."
      >
        <div className="flex items-center justify-between gap-4">
          <div className="space-y-0.5">
            <p className="text-xs font-bold text-foreground">Export all your data</p>
            <p className="text-[10px] leading-relaxed text-muted-foreground/75">
              A JSON file with your profile, resumes, reports, applications, contacts and campaigns.
            </p>
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={exportData}
            disabled={exporting}
            className="shrink-0 cursor-pointer"
          >
            {exporting ? (
              <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="mr-1.5 h-3.5 w-3.5" />
            )}
            Download
          </Button>
        </div>

        <Separator />

        <div className="space-y-3">
          {DELETABLE_RESOURCES.map((resource) => (
            <div key={resource.value} className="flex items-center justify-between gap-4">
              <div className="min-w-0 space-y-0.5">
                <p className="text-xs font-bold text-foreground">Delete all {resource.label.toLowerCase()}</p>
                <p className="text-[10px] leading-relaxed text-muted-foreground/75">
                  {resource.description}
                </p>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setPendingResource(resource)}
                disabled={clearing === resource.value}
                className="shrink-0 cursor-pointer border-error/30 text-error hover:bg-error/10"
              >
                {clearing === resource.value ? (
                  <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="mr-1.5 h-3.5 w-3.5" />
                )}
                Delete
              </Button>
            </div>
          ))}
        </div>
      </SettingsCard>

      {/* Danger zone */}
      <SettingsCard
        id="danger"
        icon={AlertTriangle}
        title="Danger Zone"
        description="Irreversible actions."
        tone="danger"
      >
        <div className="flex items-center justify-between gap-4">
          <div className="min-w-0 space-y-0.5">
            <p className="text-xs font-bold text-foreground">Delete your account</p>
            <p className="text-[10px] leading-relaxed text-muted-foreground/75">
              Permanently removes your account, files and every record. This cannot be undone —
              export your data first if you might want it.
            </p>
          </div>
          <Button
            size="sm"
            variant="destructive"
            onClick={() => setDeleteOpen(true)}
            className="shrink-0 cursor-pointer"
          >
            <Trash2 className="mr-1.5 h-3.5 w-3.5" />
            Delete account
          </Button>
        </div>
      </SettingsCard>

      <ConfirmationDialog
        open={Boolean(pendingResource)}
        onOpenChange={(v) => !v && setPendingResource(null)}
        title={`Delete all ${pendingResource?.label.toLowerCase() ?? ""}?`}
        description={`${pendingResource?.description ?? ""} This cannot be undone.`}
        confirmText="Delete"
        variant="destructive"
        onConfirm={() => {
          const resource = pendingResource
          setPendingResource(null)
          if (resource) clear(resource)
        }}
      />

      <DeleteAccountDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        data={data}
        onDeleted={onDeleted}
      />
    </>
  )
}

export default DataManagementSection
