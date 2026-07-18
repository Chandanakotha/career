// Dashboard welcome header: time-based greeting, user name, current date,
// profile avatar and the global quick-search.
import { Avatar, AvatarImage, AvatarFallback } from "@/components/ui/Avatar"
import DashboardSearch from "./DashboardSearch"

function greeting(date = new Date()) {
  const hour = date.getHours()
  if (hour < 12) return "Good morning"
  if (hour < 18) return "Good afternoon"
  return "Good evening"
}

export const WelcomeHeader = ({ user }) => {
  const name = user?.full_name || "Candidate"
  const firstName = name.split(" ")[0]
  const today = new Date().toLocaleDateString("en-US", {
    weekday: "long", month: "long", day: "numeric", year: "numeric",
  })

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 shadow-sm md:flex-row md:items-center md:justify-between">
      <div className="flex items-center gap-4">
        <Avatar className="h-12 w-12">
          <AvatarImage src={user?.avatar_url} alt={name} />
          <AvatarFallback className="bg-primary/20 text-primary text-sm font-bold uppercase">
            {name.substring(0, 2)}
          </AvatarFallback>
        </Avatar>
        <div>
          <h2 className="text-lg font-bold tracking-tight text-foreground">
            {greeting()}, {firstName} 👋
          </h2>
          <p className="text-xs text-muted-foreground/80">{today}</p>
        </div>
      </div>
      <DashboardSearch />
    </div>
  )
}

export default WelcomeHeader
