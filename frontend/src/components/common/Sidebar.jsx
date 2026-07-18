import { NavLink, useLocation } from "react-router-dom"
import {
  LayoutDashboard,
  FileText,
  ShieldCheck,
  FileEdit,
  FileCheck,
  Briefcase,
  Mail,
  BarChart3,
  Settings,
  HelpCircle,
  User,
  ChevronLeft,
  ChevronRight,
  X,
  Sparkles,
} from "lucide-react"
import { cn } from "@/lib/utils"
import { useLayout } from "./ThemeWrapper"

const navigationItems = [
  { name: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
  { name: "Resume", path: "/resume", icon: FileText },
  { name: "ATS Checker", path: "/ats-checker", icon: ShieldCheck },
  { name: "Resume Builder", path: "/resume-builder", icon: FileEdit },
  { name: "JD Matching", path: "/jd-matching", icon: FileCheck },
  { name: "Applications", path: "/applications", icon: Briefcase },
  { name: "Cold Emails", path: "/cold-emails", icon: Mail },
  { name: "Analytics", path: "/analytics", icon: BarChart3 },
  { name: "Settings", path: "/settings", icon: Settings },
  { name: "Profile", path: "/profile", icon: User },
  { name: "Help", path: "/help", icon: HelpCircle },
]

export const Sidebar = () => {
  const { sidebarCollapsed, toggleSidebar, mobileMenuOpen, setMobileMenuOpen } = useLayout()
  const location = useLocation()

  return (
    <>
      {/* Mobile Sidebar Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden backdrop-blur-[2px]"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={cn(
          "fixed top-0 bottom-0 left-0 z-40 flex flex-col bg-sidebar border-r border-border transition-all duration-300 md:translate-x-0",
          sidebarCollapsed ? "w-16" : "w-60",
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        {/* Sidebar Header */}
        <div className="flex h-16 items-center justify-between px-4 border-b border-border">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary shadow-md shadow-primary/20">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            {!sidebarCollapsed && (
              <span className="font-bold text-lg tracking-tight text-foreground whitespace-nowrap">
                CareerAI
              </span>
            )}
          </div>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="md:hidden text-muted-foreground hover:text-foreground p-1 rounded-md"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 space-y-1 p-3 overflow-y-auto">
          {navigationItems.map((item) => {
            const Icon = item.icon
            const isActive = location.pathname === item.path

            return (
              <NavLink
                key={item.name}
                to={item.path}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all duration-200 group relative",
                    isActive
                      ? "bg-primary/10 text-primary"
                      : "text-muted-foreground hover:bg-card hover:text-foreground",
                    sidebarCollapsed && "justify-center"
                  )
                }
              >
                <Icon className={cn("h-4.5 w-4.5 shrink-0 transition-colors", isActive ? "text-primary" : "text-muted-foreground group-hover:text-foreground")} />
                {!sidebarCollapsed && <span className="truncate">{item.name}</span>}

                {/* Tooltip on Collapsed Sidebar */}
                {sidebarCollapsed && (
                  <div className="absolute left-full ml-2 px-2 py-1 rounded bg-card border border-border text-foreground text-xs font-semibold whitespace-nowrap opacity-0 pointer-events-none group-hover:opacity-100 transition-opacity z-50 shadow-lg">
                    {item.name}
                  </div>
                )}
              </NavLink>
            )
          })}
        </nav>

        {/* Collapse Button Desktop */}
        <div className="hidden md:flex p-3 border-t border-border/60 justify-end">
          <button
            onClick={toggleSidebar}
            className="flex h-7 w-7 items-center justify-center rounded-md border border-border hover:bg-card text-muted-foreground hover:text-foreground transition-all duration-200"
          >
            {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>
      </aside>
    </>
  )
}
export default Sidebar
