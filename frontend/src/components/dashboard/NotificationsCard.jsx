// Notifications panel — rule-based alerts derived from the user's data.
import { Bell } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import NotificationCard from "./NotificationCard"

export const NotificationsCard = ({ notifications = [] }) => {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center gap-2">
          <Bell className="h-4 w-4 text-primary" /> Notifications
        </CardTitle>
        <CardDescription>Things that may need your attention.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2.5">
        {notifications.length === 0 ? (
          <p className="py-4 text-center text-xs text-muted-foreground/60">You're all caught up.</p>
        ) : (
          notifications.map((n) => <NotificationCard key={n.id} notification={n} />)
        )}
      </CardContent>
    </Card>
  )
}

export default NotificationsCard
