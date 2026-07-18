// Insights & Recommendations. Both lists come straight from the backend, which
// only emits a statement when the underlying figures support it — so this
// component renders, and never infers.
import { Sparkles, Lightbulb } from "lucide-react"
import InsightCard from "@/components/analytics/InsightCard"
import RecommendationCard from "@/components/analytics/RecommendationCard"
import SectionHeading from "@/components/analytics/SectionHeading"

export const InsightsSection = ({ insights = [], recommendations = [] }) => {
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <section className="space-y-4">
        <SectionHeading
          icon={Sparkles}
          title="Insights"
          description="What your data shows — nothing inferred beyond it."
        />
        <div className="space-y-3">
          {insights.map((insight) => (
            <InsightCard key={insight.id} insight={insight} />
          ))}
        </div>
      </section>

      <section className="space-y-4">
        <SectionHeading
          icon={Lightbulb}
          title="Recommendations"
          description="Next steps, each tied to a figure above."
        />
        <div className="space-y-3">
          {recommendations.map((rec) => (
            <RecommendationCard key={rec.id} recommendation={rec} />
          ))}
        </div>
      </section>
    </div>
  )
}

export default InsightsSection
