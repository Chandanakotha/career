// Cold Email Overview — contact/send counts, today's limit and latest campaign,
// driven by the aggregated dashboard payload.
import { Link } from "react-router-dom"
import { ArrowRight, Mail } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { Badge } from "@/components/ui/Badge"
import SummaryPanel from "./SummaryPanel"
import ProgressCard from "./ProgressCard"

function campaignVariant(status) {
  const s = (status || "").toLowerCase()
  if (s === "completed") return "success"
  if (s === "running") return "warning"
  if (s === "stopped") return "error"
  return "secondary"
}

export const ColdEmailOverviewCard = ({ email }) => {
  const e = email || {}
  const campaign = e.latest_campaign

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center justify-between">
          <span className="flex items-center gap-2"><Mail className="h-4 w-4 text-primary" /> Cold Email</span>
          <Badge variant="outline" className="text-[10px]">{e.total_contacts ?? 0} Contacts</Badge>
        </CardTitle>
        <CardDescription>Outreach progress across your contacts.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <SummaryPanel
          columns={3}
          items={[
            { label: "Not Mailed", value: e.not_mailed ?? 0, tone: "default" },
            { label: "Mailed", value: e.mailed ?? 0, tone: "success" },
            { label: "Failed", value: e.failed ?? 0, tone: "error" },
          ]}
        />

        <ProgressCard
          label="Outreach completed"
          value={e.percentage ?? 0}
          caption={`${e.mailed ?? 0}/${e.total_contacts ?? 0}`}
        />

        <div className="grid grid-cols-2 gap-2 text-center">
          <div className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
            <span className="block text-[10px] text-muted-foreground">Today's Limit</span>
            <span className="mt-0.5 block text-sm font-bold text-foreground">{e.daily_limit ?? 0}</span>
          </div>
          <div className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
            <span className="block text-[10px] text-muted-foreground">Remaining Today</span>
            <span className="mt-0.5 block text-sm font-bold text-foreground">{e.remaining_today ?? 0}</span>
          </div>
        </div>

        {campaign && (
          <div className="flex items-center justify-between rounded-lg border border-border/50 bg-secondary/20 px-3 py-2 text-xs">
            <div className="min-w-0">
              <p className="font-semibold text-foreground">Latest Campaign</p>
              <p className="mt-0.5 text-muted-foreground/70">{campaign.sent} sent · {campaign.failed} failed</p>
            </div>
            <Badge variant={campaignVariant(campaign.status)} className="shrink-0 text-[9px] font-bold uppercase">
              {campaign.status}
            </Badge>
          </div>
        )}

        <Link
          to="/cold-emails/campaign"
          className="flex items-center justify-center gap-1 rounded-lg border border-border/60 py-2 text-xs font-semibold text-primary hover:bg-primary/5"
        >
          Open Campaign <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </CardContent>
    </Card>
  )
}

export default ColdEmailOverviewCard
