import { useLocation, useNavigate } from "react-router-dom"
import { Menu, Bell, Search, LogOut, User, Settings, HelpCircle } from "lucide-react"
import { cn } from "@/lib/utils"
import { useLayout } from "./ThemeWrapper"
import { useAuth } from "@/context/AuthContext"
import { Avatar, AvatarImage, AvatarFallback } from "@/components/ui/Avatar"
import {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
} from "@/components/ui/DropdownMenu"
import { Button } from "@/components/ui/Button"

export const Navbar = () => {
  const { toggleMobileMenu, sidebarCollapsed } = useLayout()
  const { user, logoutUser } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const handleLogout = () => {
    logoutUser()
    navigate("/login")
  }

  const getPageTitle = (pathname) => {
    const pathMap = {
      "/dashboard": "Dashboard",
      "/resume": "Resume Analyzer",
      "/ats-checker": "ATS Checker",
      "/resume-builder": "Resume Builder",
      "/jd-matching": "JD Matching",
      "/applications": "Applications Tracker",
      "/cold-emails": "Cold Emails",
      "/analytics": "Analytics & Metrics",
      "/settings": "Settings",
      "/profile": "My Profile",
      "/help": "Help & Support",
    }
    return pathMap[pathname] || "Dashboard"
  }

  return (
    <header
      className={cn(
        "fixed top-0 right-0 left-0 z-30 flex h-16 items-center justify-between border-b border-border bg-sidebar/80 backdrop-blur-md px-6 transition-all duration-300",
        sidebarCollapsed ? "md:left-16" : "md:left-60"
      )}
    >
      {/* Left section: Hamburger (mobile) & Title */}
      <div className="flex items-center gap-4">
        <button
          onClick={toggleMobileMenu}
          className="md:hidden text-muted-foreground hover:text-foreground p-1.5 rounded-md hover:bg-card border border-border cursor-pointer"
        >
          <Menu className="h-5 w-5" />
        </button>
        <h1 className="text-base font-bold text-foreground truncate select-none">
          {getPageTitle(location.pathname)}
        </h1>
      </div>

      {/* Right section: Search bar placeholder, Notification, User Profile */}
      <div className="flex items-center gap-4">
        {/* Search Bar Placeholder */}
        <div className="hidden sm:flex items-center gap-2 cursor-pointer w-64 bg-card hover:bg-card/85 border border-border rounded-lg px-3 py-1.5 text-xs text-muted-foreground transition-all duration-150">
          <Search className="h-3.5 w-3.5 text-muted-foreground/60" />
          <span>Search dashboard...</span>
          <kbd className="ml-auto pointer-events-none inline-flex h-5 select-none items-center gap-1 rounded border border-border bg-secondary px-1.5 font-mono text-[9px] font-medium text-muted-foreground/80 opacity-100">
            <span>⌘</span>K
          </kbd>
        </div>

        {/* Notifications Icon Button */}
        <Button variant="ghost" size="icon" className="relative text-muted-foreground hover:text-foreground cursor-pointer">
          <Bell className="h-4.5 w-4.5" />
          <span className="absolute top-2.5 right-2.5 h-1.5 w-1.5 rounded-full bg-primary" />
        </Button>

        {/* User Profile Dropdown */}
        <DropdownMenu>
          <DropdownMenuTrigger className="focus:outline-none cursor-pointer">
            <Avatar className="h-8 w-8 hover:opacity-90 transition-opacity">
              <AvatarImage src={user?.avatar_url} alt={user?.full_name} />
              <AvatarFallback className="text-xs uppercase bg-primary/20 text-primary">
                {user?.full_name?.substring(0, 2) || "AI"}
              </AvatarFallback>
            </Avatar>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="font-normal">
              <div className="flex flex-col space-y-1">
                <p className="text-sm font-semibold leading-none text-foreground truncate">{user?.full_name || "Career Candidate"}</p>
                <p className="text-xs leading-none text-muted-foreground truncate">{user?.email || "candidate@careersaas.com"}</p>
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="cursor-pointer" onClick={() => navigate("/profile")}>
              <User className="mr-2 h-4 w-4 text-muted-foreground" />
              <span>My Profile</span>
            </DropdownMenuItem>
            <DropdownMenuItem className="cursor-pointer" onClick={() => navigate("/settings")}>
              <Settings className="mr-2 h-4 w-4 text-muted-foreground" />
              <span>Settings</span>
            </DropdownMenuItem>
            <DropdownMenuItem className="cursor-pointer" onClick={() => navigate("/help")}>
              <HelpCircle className="mr-2 h-4 w-4 text-muted-foreground" />
              <span>Help & Support</span>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="cursor-pointer text-destructive focus:bg-destructive/10 focus:text-destructive" onClick={handleLogout}>
              <LogOut className="mr-2 h-4 w-4" />
              <span>Sign out</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  )
}
export default Navbar
