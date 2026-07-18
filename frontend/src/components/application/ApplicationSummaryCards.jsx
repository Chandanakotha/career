// Dashboard summary cards for the tracker — updated automatically from the list.
import { Briefcase, Clock, Users, Gift, CheckCircle2, XCircle, Percent } from "lucide-react"

function StatCard({ icon: Icon, label, value, accent }) {
  return (
    <div className="rounded-lg border border-border/60 bg-card p-3">
      <div className="flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-secondary">
          <Icon className={`h-4 w-4 ${accent || "text-primary"}`} />
        </div>
        <div>
          <p className="text-base font-bold leading-none text-foreground">{value}</p>
          <p className="mt-1 text-[11px] font-medium text-muted-foreground/70">{label}</p>
        </div>
      </div>
    </div>
  )
}

export const ApplicationSummaryCards = ({ summary }) => {
  const s = summary || {}
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
      <StatCard icon={Briefcase} label="Total" value={s.total ?? 0} />
      <StatCard icon={Clock} label="Waiting" value={s.waiting ?? 0} accent="text-warning" />
      <StatCard icon={Users} label="Interviews" value={s.interviews ?? 0} accent="text-primary" />
      <StatCard icon={Gift} label="Offers" value={s.offers ?? 0} accent="text-success" />
      <StatCard icon={CheckCircle2} label="Selected" value={s.selected ?? 0} accent="text-success" />
      <StatCard icon={XCircle} label="Rejected" value={s.rejected ?? 0} accent="text-error" />
      <StatCard icon={Percent} label="Response Rate" value={`${s.response_rate ?? 0}%`} accent="text-primary" />
    </div>
  )
}

export default ApplicationSummaryCards
