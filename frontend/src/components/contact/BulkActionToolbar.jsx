// Toolbar shown when contacts are selected: update status, export, delete, clear.
import { Download, Trash2, X } from "lucide-react"
import { Button } from "@/components/ui/Button"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { CONTACT_STATUSES } from "@/constants/api"

export const BulkActionToolbar = ({ count, onStatus, onExport, onDelete, onClear }) => {
  if (count === 0) return null
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-lg border border-primary/30 bg-primary/5 px-4 py-2.5">
      <span className="text-xs font-semibold text-foreground">{count} selected</span>

      <Select onValueChange={onStatus}>
        <SelectTrigger className="h-8 w-[170px]"><SelectValue placeholder="Set status…" /></SelectTrigger>
        <SelectContent>
          {CONTACT_STATUSES.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
        </SelectContent>
      </Select>

      <Button size="sm" variant="outline" onClick={onExport} className="cursor-pointer">
        <Download className="h-3.5 w-3.5" /> Export
      </Button>
      <Button size="sm" variant="outline" onClick={onDelete} className="cursor-pointer border-error/30 text-error hover:bg-error/10">
        <Trash2 className="h-3.5 w-3.5" /> Delete
      </Button>
      <Button size="sm" variant="ghost" onClick={onClear} className="ml-auto cursor-pointer">
        <X className="h-3.5 w-3.5" /> Clear
      </Button>
    </div>
  )
}

export default BulkActionToolbar
