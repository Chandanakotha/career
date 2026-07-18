// Summary cards for the contact list — updated automatically from the list.
import { Users, MailX, MailCheck, AlertTriangle, Ban } from "lucide-react"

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

export const ContactSummaryCards = ({ summary }) => {
  const s = summary || {}
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
      <StatCard icon={Users} label="Total Contacts" value={s.total ?? 0} />
      <StatCard icon={MailX} label="Not Mailed" value={s.not_mailed ?? 0} accent="text-muted-foreground" />
      <StatCard icon={MailCheck} label="Mailed" value={s.mailed ?? 0} accent="text-success" />
      <StatCard icon={AlertTriangle} label="Failed" value={s.failed ?? 0} accent="text-error" />
      <StatCard icon={Ban} label="Invalid Email" value={s.invalid_email ?? 0} accent="text-warning" />
    </div>
  )
}

export default ContactSummaryCards
