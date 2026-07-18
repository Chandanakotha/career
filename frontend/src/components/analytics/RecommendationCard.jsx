// A single recommendation. Each one is tied to a real figure by the backend and
// may carry a deep link into the module that acts on it.
import { useNavigate } from "react-router-dom"
import { Lightbulb, ArrowRight } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"

export const RecommendationCard = ({ recommendation }) => {
  const navigate = useNavigate()
  if (!recommendation) return null

  const { title, message, action_label: actionLabel, action_path: actionPath } = recommendation

  return (
    <Card className="border border-border/80">
      <CardContent className="flex gap-3 p-4">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-primary/20 bg-primary/10 text-primary">
          <Lightbulb className="h-4 w-4" />
        </div>
        <div className="min-w-0 flex-1 space-y-1.5">
          <p className="text-xs font-bold text-foreground">{title}</p>
          <p className="text-[11px] leading-relaxed text-muted-foreground/85">{message}</p>
          {actionLabel && actionPath && (
            <Button
              variant="ghost"
              size="sm"
              className="h-7 -ml-2 px-2 text-[11px] text-primary cursor-pointer"
              onClick={() => navigate(actionPath)}
            >
              {actionLabel}
              <ArrowRight className="ml-1 h-3 w-3" />
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

export default RecommendationCard
