// Global dashboard search. Debounced query against /api/dashboard/search,
// results grouped visually by type, keyboard/blur dismissible.
import { useEffect, useRef, useState } from "react"
import { useNavigate } from "react-router-dom"
import { Search, FileText, Briefcase, ClipboardList, Users, Loader2 } from "lucide-react"
import { dashboardService } from "@/services/dashboardService"

const TYPE_ICON = {
  resume: FileText,
  job: Briefcase,
  application: ClipboardList,
  contact: Users,
}

export const DashboardSearch = () => {
  const [query, setQuery] = useState("")
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false)
  const containerRef = useRef(null)
  const navigate = useNavigate()

  // Debounced search. All state updates happen inside the deferred callback so
  // none run synchronously in the effect body.
  useEffect(() => {
    const term = query.trim()
    let cancelled = false
    const handle = setTimeout(async () => {
      if (term.length < 2) {
        setResults([])
        setLoading(false)
        return
      }
      setLoading(true)
      try {
        const data = await dashboardService.search(term)
        if (!cancelled) setResults(data.results || [])
      } catch {
        if (!cancelled) setResults([])
      } finally {
        if (!cancelled) setLoading(false)
      }
    }, 250)
    return () => {
      cancelled = true
      clearTimeout(handle)
    }
  }, [query])

  // Close on outside click.
  useEffect(() => {
    const onClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) setOpen(false)
    }
    document.addEventListener("mousedown", onClick)
    return () => document.removeEventListener("mousedown", onClick)
  }, [])

  const go = (path) => {
    setOpen(false)
    setQuery("")
    navigate(path)
  }

  const showDropdown = open && query.trim().length >= 2

  return (
    <div ref={containerRef} className="relative w-full sm:w-80">
      <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-xs transition-colors focus-within:border-primary/40">
        <Search className="h-3.5 w-3.5 shrink-0 text-muted-foreground/60" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => setOpen(true)}
          placeholder="Search jobs, applications, contacts, resumes..."
          className="w-full bg-transparent text-foreground placeholder:text-muted-foreground/60 focus:outline-none"
          aria-label="Search dashboard"
        />
        {loading && <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-muted-foreground/60" />}
      </div>

      {showDropdown && (
        <div className="absolute z-40 mt-2 w-full overflow-hidden rounded-lg border border-border bg-card shadow-lg animate-fade-in-scale">
          {results.length === 0 && !loading ? (
            <p className="px-3 py-4 text-center text-xs text-muted-foreground/60">
              No matches for “{query.trim()}”.
            </p>
          ) : (
            <ul className="max-h-72 overflow-y-auto py-1">
              {results.map((r, i) => {
                const Icon = TYPE_ICON[r.type] || Search
                return (
                  <li key={i}>
                    <button
                      onClick={() => go(r.path)}
                      className="flex w-full items-center gap-2.5 px-3 py-2 text-left transition-colors hover:bg-secondary/50 cursor-pointer"
                    >
                      <Icon className="h-3.5 w-3.5 shrink-0 text-primary" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-xs font-medium text-foreground">{r.label}</span>
                        {r.sublabel && (
                          <span className="block truncate text-[10px] text-muted-foreground/70">{r.sublabel}</span>
                        )}
                      </span>
                      <span className="shrink-0 text-[9px] uppercase tracking-wide text-muted-foreground/50">{r.type}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}

export default DashboardSearch
