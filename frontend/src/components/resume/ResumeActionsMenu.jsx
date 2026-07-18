import { MoreHorizontal, Eye, Download, Pencil, RefreshCw, CheckCircle2, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/Button"
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
} from "@/components/ui/DropdownMenu"

/**
 * Actions menu for a single resume. All actions are passed in as callbacks so
 * this component stays presentational and reusable (table row, card, details).
 */
export const ResumeActionsMenu = ({
  resume,
  onPreview,
  onDownload,
  onRename,
  onReplace,
  onSetActive,
  onDelete,
  align = "end",
}) => {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 cursor-pointer"
          aria-label={`Actions for ${resume.resume_name}`}
        >
          <MoreHorizontal className="h-4 w-4" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align={align} className="w-44">
        <DropdownMenuLabel>Actions</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => onPreview?.(resume)} className="cursor-pointer">
          <Eye className="mr-2 h-4 w-4" /> Preview
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => onDownload?.(resume)} className="cursor-pointer">
          <Download className="mr-2 h-4 w-4" /> Download
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => onRename?.(resume)} className="cursor-pointer">
          <Pencil className="mr-2 h-4 w-4" /> Rename
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => onReplace?.(resume)} className="cursor-pointer">
          <RefreshCw className="mr-2 h-4 w-4" /> Replace
        </DropdownMenuItem>
        {!resume.is_active && (
          <DropdownMenuItem onClick={() => onSetActive?.(resume)} className="cursor-pointer">
            <CheckCircle2 className="mr-2 h-4 w-4" /> Set Active
          </DropdownMenuItem>
        )}
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onClick={() => onDelete?.(resume)}
          className="cursor-pointer text-error focus:text-error hover:text-error"
        >
          <Trash2 className="mr-2 h-4 w-4" /> Delete
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

export default ResumeActionsMenu
