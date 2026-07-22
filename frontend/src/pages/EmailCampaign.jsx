import { useEffect, useState } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import { Users, Eraser, Loader2 } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { useEmailCampaign } from "@/hooks/useEmailCampaign"
import { emailService } from "@/services/emailService"
import TemplateEditor from "@/components/email/TemplateEditor"
import PreviewCard from "@/components/email/PreviewCard"
import SchedulerCard from "@/components/email/SchedulerCard"
import ProgressCard from "@/components/email/ProgressCard"
import GmailConnectCard from "@/components/email/GmailConnectCard"
import CampaignHistoryTable from "@/components/email/CampaignHistoryTable"
import EmailLogsTable from "@/components/email/EmailLogsTable"

export const EmailCampaign = () => {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { status, template, history, logs, loading, error, refresh } = useEmailCampaign()

  // Draft template (for live preview while editing).
  const [draft, setDraft] = useState(null)
  const [retryOpen, setRetryOpen] = useState(false)
  const [clearOpen, setClearOpen] = useState(false)
  const [working, setWorking] = useState(false)

  // Handle the return from Google's OAuth consent (?gmail=connected|error).
  useEffect(() => {
    const result = searchParams.get("gmail")
    if (!result) return
    if (result === "connected") toast.success("Gmail connected!")
    else toast.error("Could not connect Gmail. Please try again.")
    searchParams.delete("gmail")
    searchParams.delete("reason")
    setSearchParams(searchParams, { replace: true })
    refresh()
    // Run once on the OAuth redirect only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const templateExists = status?.template_exists
  const templateData = template
  const preview = draft || {
    subject: templateData?.subject || "",
    body: templateData?.body || "",
    signature: templateData?.signature || "",
  }
  const hasFailed = (status?.progress?.failed ?? 0) > 0

  const doRetry = async () => {
    setWorking(true)
    try {
      const res = await emailService.retry("all")
      toast.success(res.message || "Retry complete.")
      setRetryOpen(false)
      await refresh()
    } catch (err) {
      toast.error(err.message || "Retry failed.")
    } finally {
      setWorking(false)
    }
  }

  const doClear = async () => {
    setWorking(true)
    try {
      const res = await emailService.clear()
      toast.success(res.message || "Marks cleared.")
      setClearOpen(false)
      await refresh()
    } catch (err) {
      toast.error(err.message || "Clear failed.")
    } finally {
      setWorking(false)
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Cold Email Campaign"
        description="Create one template, schedule sends, and track delivery — powered by your contacts."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Contacts", path: "/cold-emails" }, { label: "Campaign" }]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/cold-emails")} className="cursor-pointer">
          <Users className="h-3.5 w-3.5" /> Contacts
        </Button>
        <Button variant="outline" size="sm" onClick={() => setClearOpen(true)} className="cursor-pointer">
          <Eraser className="h-3.5 w-3.5" /> Clear Marks
        </Button>
      </PageHeader>

      {error ? (
        <ErrorState title="Couldn't load campaign" message={error} onRetry={refresh} />
      ) : loading ? (
        <CampaignSkeleton />
      ) : (
        <>
          <GmailConnectCard gmail={status?.gmail} onChanged={refresh} />

          <ProgressCard
            progress={status?.progress}
            templateExists={templateExists}
            gmailConnected={status?.gmail?.connected}
            onChanged={refresh}
          />

          <div className="grid gap-6 lg:grid-cols-2">
            <TemplateEditor
              template={templateData}
              onChange={setDraft}
              onSaved={() => { setDraft(null); refresh() }}
            />
            <PreviewCard subject={preview.subject} body={preview.body} signature={preview.signature} />
          </div>

          <SchedulerCard scheduler={status?.scheduler} onSaved={refresh} />

          <div className="grid gap-6 lg:grid-cols-2">
            <CampaignHistoryTable campaigns={history} />
            <EmailLogsTable logs={logs} hasFailed={hasFailed} onRetryFailed={() => setRetryOpen(true)} />
          </div>

          <p className="text-[11px] text-muted-foreground/50">Email provider: {status?.provider}</p>
        </>
      )}

      {/* Retry dialog */}
      <Dialog open={retryOpen} onOpenChange={(o) => !working && setRetryOpen(o)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Retry failed emails?</DialogTitle>
            <DialogDescription>
              All contacts with status "Failed" will be re-sent. Successful ones become "Mailed".
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRetryOpen(false)} disabled={working} className="cursor-pointer">Cancel</Button>
            <Button onClick={doRetry} disabled={working} className="cursor-pointer">
              {working && <Loader2 className="h-4 w-4 animate-spin" />} Retry All Failed
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Clear marks dialog */}
      <Dialog open={clearOpen} onOpenChange={(o) => !working && setClearOpen(o)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Clear all marks?</DialogTitle>
            <DialogDescription>
              Every contact returns to "Not Mailed" so the campaign can start again from the beginning. This does not delete any contacts or logs.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setClearOpen(false)} disabled={working} className="cursor-pointer">Cancel</Button>
            <Button variant="destructive" onClick={doClear} disabled={working} className="cursor-pointer">
              {working && <Loader2 className="h-4 w-4 animate-spin" />} Clear All Marks
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function CampaignSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-40 rounded-lg" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-80 rounded-lg" />
        <Skeleton className="h-80 rounded-lg" />
      </div>
      <Skeleton className="h-56 rounded-lg" />
    </div>
  )
}

export default EmailCampaign
