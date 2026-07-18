// Email logs: recipient, time sent, status, failure reason, provider response.
// Includes a Retry Failed action.
import { RefreshCw } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import {
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "@/components/ui/Table"
import { formatDateTime } from "@/lib/helpers"
import EmailStatusBadge from "./EmailStatusBadge"

export const EmailLogsTable = ({ logs, onRetryFailed, hasFailed }) => (
  <Card>
    <CardHeader className="pb-3">
      <CardTitle className="flex items-center justify-between text-sm">
        <span>Email Logs</span>
        {hasFailed && (
          <Button size="sm" variant="outline" onClick={onRetryFailed} className="cursor-pointer">
            <RefreshCw className="h-3.5 w-3.5" /> Retry Failed
          </Button>
        )}
      </CardTitle>
    </CardHeader>
    <CardContent>
      {logs.length === 0 ? (
        <p className="text-xs text-muted-foreground/60">No emails sent yet.</p>
      ) : (
        <div className="w-full overflow-x-auto">
          <Table className="min-w-[640px]">
            <TableHeader>
              <TableRow>
                <TableHead>Recipient</TableHead>
                <TableHead>Sent</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Details</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {logs.map((l) => (
                <TableRow key={l.id}>
                  <TableCell className="max-w-[200px] truncate text-foreground/90" title={l.recipient}>{l.recipient}</TableCell>
                  <TableCell className="whitespace-nowrap text-muted-foreground">{formatDateTime(l.sent_at)}</TableCell>
                  <TableCell><EmailStatusBadge status={l.status} /></TableCell>
                  <TableCell className="max-w-[240px] truncate text-xs text-muted-foreground" title={l.failure_reason || l.provider_response || ""}>
                    {l.status === "failed" ? (l.failure_reason || "—") : (l.provider_response || "Delivered")}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </CardContent>
  </Card>
)

export default EmailLogsTable
