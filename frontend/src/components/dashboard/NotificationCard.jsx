// A single notification row with a type-coloured icon and an optional action.
import { useNavigate } from "react-router-dom"
import { Info, AlertTriangle, XCircle, CheckCircle2, ArrowRight } from "lucide-react"

const META = {
  info: { icon: Info, color: "text-primary", ring: "bg-primary/10 border-primary/20" },
  warning: { icon: AlertTriangle, color: "text-warning", ring: "bg-warning/10 border-warning/20" },
  error: { icon: XCircle, color: "text-error", ring: "bg-error/10 border-error/20" },
  success: { icon: CheckCircle2, color: "text-success", ring: "bg-success/10 border-success/20" },
}

export const NotificationCard = ({ notification }) => {
  const navigate = useNavigate()
  const meta = META[notification.type] || META.info
  const Icon = meta.icon

  return (
    <div className="flex items-start gap-3 rounded-lg border border-border/60 bg-secondary/15 p-3">
      <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${meta.ring} ${meta.color}`}>
        <Icon className="h-4 w-4" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-xs font-semibold text-foreground">{notification.title}</p>
        <p className="mt-0.5 text-[11px] leading-relaxed text-muted-foreground/80">{notification.message}</p>
        {notification.action_label && notification.action_path && (
          <button
            onClick={() => navigate(notification.action_path)}
            className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-primary hover:underline cursor-pointer"
          >
            {notification.action_label}
            <ArrowRight className="h-3 w-3" />
          </button>
        )}
      </div>
    </div>
  )
}

export default NotificationCard
