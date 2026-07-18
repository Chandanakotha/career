// Recent Activity — newest-first feed derived from all modules.
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import ActivityTimeline from "./ActivityTimeline"

export const RecentActivityCard = ({ activity = [] }) => {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm">Recent Activity</CardTitle>
        <CardDescription>Your latest actions across the platform.</CardDescription>
      </CardHeader>
      <CardContent>
        <ActivityTimeline items={activity} />
      </CardContent>
    </Card>
  )
}

export default RecentActivityCard
