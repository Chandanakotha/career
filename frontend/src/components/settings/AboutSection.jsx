// About: versions, live database status, support and policy links.
import { Info, CheckCircle2, XCircle, ExternalLink } from "lucide-react"
import { Link } from "react-router-dom"
import SettingsCard from "@/components/settings/SettingsCard"
import { Badge } from "@/components/ui/Badge"
import { Separator } from "@/components/ui/Separator"

function Fact({ label, children }) {
  return (
    <div className="flex items-center justify-between gap-4 py-1.5">
      <span className="text-[11px] text-muted-foreground/85">{label}</span>
      <span className="text-xs font-medium text-foreground">{children}</span>
    </div>
  )
}

export const AboutSection = ({ about = {} }) => {
  const db = about.database_status || {}

  return (
    <SettingsCard id="about" icon={Info} title="About" description="Version and support information.">
      <div className="divide-y divide-border/40">
        <Fact label="Application version">{about.app_version || "—"}</Fact>
        <Fact label="Backend version">{about.backend_version || "—"}</Fact>
        <Fact label="Database">
          {db.connected ? (
            <Badge variant="success" className="gap-1 text-[10px]">
              <CheckCircle2 className="h-3 w-3" />
              {db.message || "Connected"}
            </Badge>
          ) : (
            <Badge variant="error" className="gap-1 text-[10px]">
              <XCircle className="h-3 w-3" />
              {db.message || "Unavailable"}
            </Badge>
          )}
        </Fact>
        {about.email_provider && <Fact label="Email provider">{about.email_provider}</Fact>}
        {about.storage_backend && <Fact label="File storage">{about.storage_backend}</Fact>}
        <Fact label="Support">
          <a
            href={`mailto:${about.support_email}`}
            className="text-primary hover:underline"
          >
            {about.support_email}
          </a>
        </Fact>
      </div>

      <Separator />

      <div className="flex flex-wrap gap-3">
        {[
          { to: about.privacy_policy_url, label: "Privacy Policy" },
          { to: about.terms_url, label: "Terms of Service" },
          { to: about.licenses_url, label: "Open Source Licenses" },
        ]
          .filter((l) => l.to)
          .map((l) => (
            <Link
              key={l.label}
              to={l.to}
              className="flex items-center gap-1 text-[11px] text-primary hover:underline"
            >
              {l.label}
              <ExternalLink className="h-3 w-3" />
            </Link>
          ))}
      </div>
    </SettingsCard>
  )
}

export default AboutSection
