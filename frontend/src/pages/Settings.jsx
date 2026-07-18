// Stage 15 — Settings & User Preferences.
// Loads the whole settings payload in one call and hands each slice to a
// section. Sections save themselves (a page-wide "Save" would let a stale
// section overwrite a fresh one) and report back, so page state stays in step
// with the server without refetching everything for one changed field.
import { useCallback, useEffect, useRef, useState } from "react"
import { useNavigate } from "react-router-dom"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import { Skeleton } from "@/components/ui/Skeleton"
import { useAuth } from "@/context/AuthContext"
import { settingsService } from "@/services/settingsService"
import ProfileSection from "@/components/settings/ProfileSection"
import AccountSection from "@/components/settings/AccountSection"
import SecuritySection from "@/components/settings/SecuritySection"
import EmailCampaignSection from "@/components/settings/EmailCampaignSection"
import PreferencesSection from "@/components/settings/PreferencesSection"
import NotificationsSection from "@/components/settings/NotificationsSection"
import DataManagementSection from "@/components/settings/DataManagementSection"
import AboutSection from "@/components/settings/AboutSection"

const SECTIONS = [
  { id: "profile", label: "Profile" },
  { id: "account", label: "Account" },
  { id: "security", label: "Security" },
  { id: "email-campaign", label: "Email Campaign" },
  { id: "resume-preferences", label: "Resume" },
  { id: "application-preferences", label: "Applications" },
  { id: "notifications", label: "Notifications" },
  { id: "data", label: "Data" },
  { id: "about", label: "About" },
]

function SettingsSkeleton() {
  return (
    <div className="space-y-6">
      {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-48 w-full" />)}
    </div>
  )
}

export const Settings = () => {
  const navigate = useNavigate()
  const { loginUser, logoutUser } = useAuth()
  const [state, setState] = useState({ status: "loading", data: null, error: null })
  const [reloadKey, setReloadKey] = useState(0)
  const requestRef = useRef(0)

  useEffect(() => {
    const requestId = ++requestRef.current
    let cancelled = false
    const run = async () => {
      try {
        const data = await settingsService.overview()
        if (!cancelled && requestId === requestRef.current) {
          setState({ status: "ready", data, error: null })
        }
      } catch (err) {
        if (!cancelled && requestId === requestRef.current) {
          setState({ status: "error", data: null, error: err?.message })
        }
      }
    }
    run()
    return () => { cancelled = true }
  }, [reloadKey])

  const refetch = useCallback(() => setReloadKey((k) => k + 1), [])

  const retry = useCallback(() => {
    setState({ status: "loading", data: null, error: null })
    setReloadKey((k) => k + 1)
  }, [])

  // Merge a section's own response into page state rather than refetching the
  // whole payload for one changed field.
  const patch = useCallback((key, value) => {
    setState((s) => (s.data ? { ...s, data: { ...s.data, [key]: value } } : s))
  }, [])

  const onProfileChanged = useCallback((profile) => patch("profile", profile), [patch])
  const onPreferencesChanged = useCallback((preferences) => patch("preferences", preferences), [patch])
  const onNotificationsChanged = useCallback((n) => patch("notifications", n), [patch])

  // Both the password change and the email change mint a replacement token —
  // swap it in before anything else fetches with the dead one.
  const onTokenChanged = useCallback((token, user) => {
    if (token) loginUser(token, user)
    refetch()
  }, [loginUser, refetch])

  const onSignedOut = useCallback(() => {
    logoutUser()
    navigate("/login")
  }, [logoutUser, navigate])

  const header = (
    <PageHeader
      title="Settings"
      description="Manage your account, security, preferences and data."
      items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Settings" }]}
    />
  )

  if (state.status === "loading") {
    return (
      <div className="space-y-6 animate-fade-in">
        {header}
        <SettingsSkeleton />
      </div>
    )
  }

  if (state.status === "error") {
    return (
      <div className="space-y-6 animate-fade-in">
        {header}
        <ErrorState
          title="Couldn't load your settings"
          message={state.error || "We couldn't fetch your settings. Please try again."}
          onRetry={retry}
        />
      </div>
    )
  }

  const d = state.data || {}

  return (
    <div className="space-y-6 animate-fade-in">
      {header}

      <div className="flex flex-col gap-6 lg:flex-row">
        {/* Section nav — plain anchors, so it needs no routing state. */}
        <nav className="lg:sticky lg:top-20 lg:h-fit lg:w-44 lg:shrink-0">
          <ul className="flex gap-1 overflow-x-auto pb-2 lg:flex-col lg:overflow-visible lg:pb-0">
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <a
                  href={`#${s.id}`}
                  className="block whitespace-nowrap rounded-md px-3 py-1.5 text-[11px] font-medium text-muted-foreground/85 transition-colors hover:bg-muted hover:text-foreground"
                >
                  {s.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <div className="min-w-0 flex-1 space-y-6">
          <ProfileSection profile={d.profile} onChanged={onProfileChanged} />
          <AccountSection account={d.account} onEmailChanged={onTokenChanged} onChanged={refetch} />
          <SecuritySection
            security={d.security}
            onTokenChanged={onTokenChanged}
            onLoggedOut={onSignedOut}
          />
          <EmailCampaignSection
            campaign={d.preferences?.email_campaign}
            onChanged={onPreferencesChanged}
          />
          <PreferencesSection preferences={d.preferences} onChanged={onPreferencesChanged} />
          <NotificationsSection notifications={d.notifications} onChanged={onNotificationsChanged} />
          <DataManagementSection data={d.data} onChanged={refetch} onDeleted={onSignedOut} />
          <AboutSection about={d.about} />
        </div>
      </div>
    </div>
  )
}

export default Settings
