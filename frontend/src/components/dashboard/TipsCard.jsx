// Tips & Suggestions — contextual guidance derived from the user's data.
import { useNavigate } from "react-router-dom"
import { Lightbulb, ArrowRight } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"

export const TipsCard = ({ tips = [] }) => {
  const navigate = useNavigate()

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center gap-2">
          <Lightbulb className="h-4 w-4 text-warning" /> Tips & Suggestions
        </CardTitle>
        <CardDescription>Smart next steps based on your activity.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2.5">
        {tips.map((tip) => (
          <div key={tip.id} className="rounded-lg border border-border/60 bg-secondary/15 p-3">
            <p className="text-xs font-semibold text-foreground">{tip.title}</p>
            <p className="mt-0.5 text-[11px] leading-relaxed text-muted-foreground/80">{tip.message}</p>
            {tip.action_label && tip.action_path && (
              <button
                onClick={() => navigate(tip.action_path)}
                className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-primary hover:underline cursor-pointer"
              >
                {tip.action_label}
                <ArrowRight className="h-3 w-3" />
              </button>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

export default TipsCard
