// The statistics grid — every figure from the Stage 13 spec, driven by the
// aggregated /api/dashboard stats block.
import {
  FileText, CheckCircle2, ShieldCheck, Gauge, Briefcase, Target,
  ClipboardList, MessageSquare, Award, Users, Send, XCircle, Clock,
} from "lucide-react"
import StatCard from "./StatCard"

export const StatisticsCards = ({ stats }) => {
  const s = stats || {}
  const cards = [
    { title: "Total Resumes", value: s.total_resumes ?? 0, icon: FileText, tone: "primary", to: "/resume" },
    { title: "Active Resume", value: s.active_resume ? "Yes" : "None", sub: s.active_resume || "Set one active", icon: CheckCircle2, tone: "success", to: "/resume" },
    { title: "ATS Reports", value: s.total_ats_reports ?? 0, icon: ShieldCheck, tone: "primary", to: "/ats-checker" },
    { title: "Avg ATS Score", value: `${s.average_ats_score ?? 0}%`, icon: Gauge, tone: "warning", to: "/ats-checker" },
    { title: "Job Descriptions", value: s.total_job_descriptions ?? 0, icon: Briefcase, tone: "primary", to: "/jd-matching" },
    { title: "Avg JD Match", value: `${s.average_jd_match_score ?? 0}%`, icon: Target, tone: "success", to: "/jd-matching" },
    { title: "Applications", value: s.applications ?? 0, icon: ClipboardList, tone: "primary", to: "/applications" },
    { title: "Interviews", value: s.interviews ?? 0, icon: MessageSquare, tone: "warning", to: "/applications" },
    { title: "Offers", value: s.offers ?? 0, icon: Award, tone: "success", to: "/applications" },
    { title: "Contacts", value: s.contacts ?? 0, icon: Users, tone: "primary", to: "/cold-emails" },
    { title: "Emails Sent", value: s.emails_sent ?? 0, icon: Send, tone: "success", to: "/cold-emails/campaign" },
    { title: "Emails Failed", value: s.emails_failed ?? 0, icon: XCircle, tone: "error", to: "/cold-emails/campaign" },
    { title: "Pending Emails", value: s.pending_emails ?? 0, icon: Clock, tone: "warning", to: "/cold-emails/campaign" },
  ]

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
      {cards.map((c) => (
        <StatCard key={c.title} {...c} />
      ))}
    </div>
  )
}

export default StatisticsCards
