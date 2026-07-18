// A single quick-action button that navigates to an existing page.
import { useNavigate } from "react-router-dom"

export const QuickActionButton = ({ label, description, icon: Icon, to }) => {
  const navigate = useNavigate()

  return (
    <button
      onClick={() => navigate(to)}
      className="flex flex-col items-start rounded-lg border border-border bg-secondary/15 p-3 text-left transition-all hover:border-primary/20 hover:bg-secondary/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring cursor-pointer group"
    >
      <div className="mb-2 flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-card transition-colors group-hover:border-primary/20 group-hover:bg-primary/10 group-hover:text-primary">
        <Icon className="h-4.5 w-4.5 text-muted-foreground transition-colors group-hover:text-primary" />
      </div>
      <span className="w-full truncate text-xs font-semibold text-foreground transition-colors group-hover:text-primary">
        {label}
      </span>
      {description && (
        <span className="mt-0.5 line-clamp-1 text-[10px] text-muted-foreground/60">{description}</span>
      )}
    </button>
  )
}

export default QuickActionButton
