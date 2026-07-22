// Connect / disconnect the Gmail account cold emails are sent from.
import { useState } from "react"
import { Mail, CheckCircle2, Loader2, LinkIcon, Unlink, AlertTriangle } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { gmailService } from "@/services/gmailService"

export const GmailConnectCard = ({ gmail, onChanged }) => {
  const [busy, setBusy] = useState(false)
  const g = gmail || {}
  const connected = g.connected
  const configured = g.configured

  const connect = async () => {
    setBusy(true)
    try {
      const { authorization_url: url } = await gmailService.connect()
      // Hand off to Google's consent screen; it redirects back to the campaign
      // page with ?gmail=connected|error which EmailCampaign handles.
      window.location.href = url
    } catch (err) {
      toast.error(err.message || "Could not start Gmail connection.")
      setBusy(false)
    }
  }

  const disconnect = async () => {
    setBusy(true)
    try {
      const res = await gmailService.disconnect()
      toast.success(res?.message || "Gmail disconnected.")
      await onChanged?.()
    } catch (err) {
      toast.error(err.message || "Could not disconnect Gmail.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Mail className="h-4 w-4 text-primary" /> Sending Account
        </CardTitle>
      </CardHeader>
      <CardContent>
        {!configured ? (
          <div className="flex items-start gap-2 rounded-lg border border-warning/25 bg-warning/10 p-3">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning" />
            <p className="text-xs text-muted-foreground/90">
              Gmail sending isn&apos;t configured on the server yet. Once Google OAuth is
              set up, you&apos;ll be able to connect your Gmail here to send cold emails.
            </p>
          </div>
        ) : connected ? (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-success/15 text-success">
                <CheckCircle2 className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs font-semibold text-foreground">Connected</p>
                <p className="text-xs text-muted-foreground/80">{g.email}</p>
              </div>
            </div>
            <Button variant="outline" size="sm" onClick={disconnect} disabled={busy} className="cursor-pointer">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Unlink className="h-4 w-4" />} Disconnect
            </Button>
          </div>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="max-w-md text-xs text-muted-foreground/80">
              Cold emails are sent from your own Gmail account — not from the app.
              Connect Gmail to start sending.
            </p>
            <Button size="sm" onClick={connect} disabled={busy} className="cursor-pointer">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <LinkIcon className="h-4 w-4" />} Connect Gmail
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default GmailConnectCard
