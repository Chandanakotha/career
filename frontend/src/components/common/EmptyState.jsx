import { Inbox, FileText, Briefcase, Mail } from "lucide-react"
import { Button } from "@/components/ui/Button"

const iconMap = {
  resume: FileText,
  applications: Briefcase,
  emails: Mail,
  default: Inbox,
}

export const EmptyState = ({
  title = "No Data Found",
  description = "Get started by creating or importing your first record.",
  type = "default",
  actionText,
  onAction,
}) => {
  const Icon = iconMap[type] || iconMap.default

  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border bg-card/30 p-8 text-center max-w-md mx-auto my-6 animate-fade-in">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-secondary border border-border/50 text-muted-foreground mb-4">
        <Icon className="h-5 w-5 text-primary" />
      </div>
      <h3 className="text-sm font-bold text-foreground mb-1.5">{title}</h3>
      <p className="text-xs text-muted-foreground/80 max-w-xs mb-5 leading-relaxed">
        {description}
      </p>
      {actionText && onAction && (
        <Button onClick={onAction} size="sm" className="font-medium cursor-pointer">
          {actionText}
        </Button>
      )}
    </div>
  )
}
export default EmptyState
