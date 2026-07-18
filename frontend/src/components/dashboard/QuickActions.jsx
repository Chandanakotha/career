// Quick Actions grid — six shortcuts that navigate to existing pages.
import { Upload, ShieldCheck, Briefcase, ClipboardList, Users, Mail } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import QuickActionButton from "./QuickActionButton"

const ACTIONS = [
  { label: "Upload Resume", description: "Add a new resume", icon: Upload, to: "/resume/upload" },
  { label: "Run ATS Check", description: "Score your resume", icon: ShieldCheck, to: "/ats-checker" },
  { label: "Upload Job Description", description: "Add a JD to match", icon: Briefcase, to: "/jd-matching/upload" },
  { label: "View Applications", description: "Track your pipeline", icon: ClipboardList, to: "/applications" },
  { label: "Import Contacts", description: "Build your outreach list", icon: Users, to: "/cold-emails" },
  { label: "Open Email Campaign", description: "Send cold emails", icon: Mail, to: "/cold-emails/campaign" },
]

export const QuickActions = () => {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm">Quick Actions</CardTitle>
        <CardDescription>Jump straight to your most-used tools.</CardDescription>
      </CardHeader>
      <CardContent className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {ACTIONS.map((action) => (
          <QuickActionButton key={action.label} {...action} />
        ))}
      </CardContent>
    </Card>
  )
}

export default QuickActions
