// Profile section: photo, name, job title and links. Email and the join date are
// read-only here — the email is changed in Account (a password-authorized step).
import { useEffect, useState } from "react"
import { User, Upload, Trash2, Loader2, Save } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Separator } from "@/components/ui/Separator"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"
import { AVATAR_ACCEPT, MAX_AVATAR_SIZE } from "@/constants/api"

const FIELDS = [
  { key: "full_name", label: "Full name", placeholder: "Jordan Blake", required: true },
  { key: "job_title", label: "Job title", placeholder: "Senior Backend Engineer" },
  { key: "linkedin_url", label: "LinkedIn", placeholder: "linkedin.com/in/you" },
  { key: "github_url", label: "GitHub", placeholder: "github.com/you" },
  { key: "portfolio_url", label: "Portfolio", placeholder: "yoursite.dev" },
]

function toForm(profile = {}) {
  return FIELDS.reduce((acc, f) => ({ ...acc, [f.key]: profile[f.key] ?? "" }), {})
}

export const ProfileSection = ({ profile = {}, onChanged }) => {
  const [form, setForm] = useState(() => toForm(profile))
  const [saving, setSaving] = useState(false)
  const [photoBusy, setPhotoBusy] = useState(false)
  const [photoUrl, setPhotoUrl] = useState(null)
  // Bumped after an upload so the photo reloads. `has_photo` alone can't be the
  // signal: replacing a photo leaves it true, and the old image would stick.
  const [photoKey, setPhotoKey] = useState(0)

  // Loaded through the service rather than a plain <img src>, because the photo
  // endpoint requires the bearer token.
  useEffect(() => {
    if (!profile.has_photo) return undefined
    let url = null
    let cancelled = false
    const run = async () => {
      const objectUrl = await settingsService.photoObjectUrl()
      if (cancelled) {
        if (objectUrl) URL.revokeObjectURL(objectUrl)
        return
      }
      url = objectUrl
      setPhotoUrl(objectUrl)
    }
    run()
    return () => {
      cancelled = true
      if (url) URL.revokeObjectURL(url)
    }
  }, [profile.has_photo, photoKey])

  const dirty = FIELDS.some((f) => (form[f.key] || "") !== (profile[f.key] ?? ""))

  const save = async () => {
    // Send only what changed — the backend leaves unsent fields alone.
    const changed = FIELDS.reduce((acc, f) => {
      if ((form[f.key] || "") !== (profile[f.key] ?? "")) acc[f.key] = form[f.key]
      return acc
    }, {})
    if (Object.keys(changed).length === 0) return
    setSaving(true)
    try {
      const { profile: updated } = await settingsService.updateProfile(changed)
      onChanged?.(updated)
      toast.success("Profile updated.")
    } catch (err) {
      toast.error(err?.message || "Couldn't update your profile.")
    } finally {
      setSaving(false)
    }
  }

  const pickPhoto = async (event) => {
    const file = event.target.files?.[0]
    event.target.value = "" // allow re-picking the same file
    if (!file) return
    if (file.size > MAX_AVATAR_SIZE) {
      toast.error("Profile photo must be 2 MB or smaller.")
      return
    }
    setPhotoBusy(true)
    try {
      const { profile: updated } = await settingsService.uploadPhoto(file)
      onChanged?.(updated)
      setPhotoKey((k) => k + 1)
      toast.success("Photo updated.")
    } catch (err) {
      toast.error(err?.message || "Couldn't upload that photo.")
    } finally {
      setPhotoBusy(false)
    }
  }

  const removePhoto = async () => {
    setPhotoBusy(true)
    try {
      const { profile: updated } = await settingsService.deletePhoto()
      onChanged?.(updated)
      toast.success("Photo removed.")
    } catch (err) {
      toast.error(err?.message || "Couldn't remove the photo.")
    } finally {
      setPhotoBusy(false)
    }
  }

  return (
    <SettingsCard
      id="profile"
      icon={User}
      title="Profile"
      description="How you appear across the app."
    >
      {/* Photo */}
      <div className="flex items-center gap-4">
        <div className="flex h-16 w-16 shrink-0 items-center justify-center overflow-hidden rounded-full border border-border bg-secondary">
          {/* Gated on has_photo as well: after a delete the effect's cleanup has
              revoked the object URL, but the state still holds the dead string. */}
          {profile.has_photo && photoUrl ? (
            <img src={photoUrl} alt="Profile" className="h-full w-full object-cover" />
          ) : (
            <User className="h-6 w-6 text-muted-foreground/60" />
          )}
        </div>
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <Button asChild size="sm" variant="outline" disabled={photoBusy} className="cursor-pointer">
              <label>
                {photoBusy ? (
                  <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Upload className="mr-1.5 h-3.5 w-3.5" />
                )}
                {profile.has_photo ? "Replace" : "Upload"}
                <input
                  type="file"
                  accept={AVATAR_ACCEPT}
                  onChange={pickPhoto}
                  disabled={photoBusy}
                  className="sr-only"
                />
              </label>
            </Button>
            {profile.has_photo && (
              <Button
                size="sm"
                variant="ghost"
                onClick={removePhoto}
                disabled={photoBusy}
                className="cursor-pointer text-error hover:bg-error/10"
              >
                <Trash2 className="mr-1.5 h-3.5 w-3.5" />
                Remove
              </Button>
            )}
          </div>
          <p className="text-[10px] text-muted-foreground/70">PNG, JPG or WebP · up to 2 MB</p>
        </div>
      </div>

      <Separator />

      {/* Fields */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {FIELDS.map((f) => (
          <div key={f.key} className="space-y-1.5">
            <label htmlFor={`profile-${f.key}`} className="text-[11px] font-semibold text-foreground">
              {f.label}
              {f.required && <span className="ml-0.5 text-error">*</span>}
            </label>
            <Input
              id={`profile-${f.key}`}
              value={form[f.key]}
              placeholder={f.placeholder}
              onChange={(e) => setForm((s) => ({ ...s, [f.key]: e.target.value }))}
              className="h-9 text-xs"
            />
          </div>
        ))}
      </div>

      {/* Read-only facts */}
      <div className="grid grid-cols-1 gap-3 rounded-lg border border-border/60 bg-muted/30 p-3 md:grid-cols-2">
        <div>
          <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Email address
          </span>
          <span className="text-xs text-foreground">{profile.email}</span>
          <span className="ml-1.5 text-[10px] text-muted-foreground/70">(change it under Account)</span>
        </div>
        <div>
          <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            Member since
          </span>
          <span className="text-xs text-foreground">
            {profile.created_at ? new Date(profile.created_at).toLocaleDateString() : "—"}
          </span>
        </div>
      </div>

      <div className="flex justify-end">
        <Button onClick={save} disabled={!dirty || saving} className="cursor-pointer">
          {saving ? (
            <>
              <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
              Saving…
            </>
          ) : (
            <>
              <Save className="mr-1.5 h-3.5 w-3.5" />
              Save profile
            </>
          )}
        </Button>
      </div>
    </SettingsCard>
  )
}

export default ProfileSection
