// Campaign history: date, attempted, sent, failed, duration.
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import {
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "@/components/ui/Table"
import { formatDateTime } from "@/lib/helpers"
import EmailStatusBadge from "./EmailStatusBadge"

function duration(seconds) {
  if (seconds == null) return "—"
  if (seconds < 60) return `${seconds.toFixed(1)}s`
  return `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`
}

export const CampaignHistoryTable = ({ campaigns }) => (
  <Card>
    <CardHeader className="pb-3"><CardTitle className="text-sm">Campaign History</CardTitle></CardHeader>
    <CardContent>
      {campaigns.length === 0 ? (
        <p className="text-xs text-muted-foreground/60">No campaigns run yet.</p>
      ) : (
        <div className="w-full overflow-x-auto">
          <Table className="min-w-[560px]">
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Trigger</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Attempted</TableHead>
                <TableHead>Sent</TableHead>
                <TableHead>Failed</TableHead>
                <TableHead>Duration</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {campaigns.map((c) => (
                <TableRow key={c.id}>
                  <TableCell className="whitespace-nowrap text-muted-foreground">{formatDateTime(c.started_at)}</TableCell>
                  <TableCell className="capitalize text-foreground/90">{c.trigger.replace("_", " ")}</TableCell>
                  <TableCell><EmailStatusBadge status={c.status} /></TableCell>
                  <TableCell>{c.attempted}</TableCell>
                  <TableCell className="text-success">{c.sent}</TableCell>
                  <TableCell className="text-error">{c.failed}</TableCell>
                  <TableCell className="text-muted-foreground">{duration(c.duration_seconds)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </CardContent>
  </Card>
)

export default CampaignHistoryTable
