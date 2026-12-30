import { Navbar } from "@/components/common/Navbar"
import { Sidebar } from "@/components/common/Sidebar"
import { useLayout } from "@/components/common/ThemeWrapper"
import { DemoBanner } from "@/demo/DemoBanner"
import { cn } from "@/lib/utils"

export const DashboardLayout = ({ children }) => {
  const { sidebarCollapsed } = useLayout()

  return (
    <div className="min-h-screen bg-background">
      <Sidebar />
      <Navbar />
      
      {/* Content wrapper */}
      <main
        className={cn(
          "min-h-[calc(100vh-4rem)] pt-20 pb-8 px-6 transition-all duration-300",
          sidebarCollapsed ? "md:pl-22" : "md:pl-66"
        )}
      >
        <div className="max-w-6xl mx-auto w-full animate-fade-in">
          <DemoBanner />
          {children}
        </div>
      </main>
    </div>
  )
}
export default DashboardLayout
