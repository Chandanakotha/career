import { Link } from "react-router-dom"
import { Home, Sparkles } from "lucide-react"
import { Button } from "../components/ui/Button"

export const NotFound = () => {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background decoration orbs */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[300px] bg-primary/5 rounded-full blur-3xl pointer-events-none select-none" />

      <div className="text-center relative z-10 animate-fade-in-scale">
        <div className="flex items-center justify-center gap-3 mb-10">
          <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shadow-lg shadow-primary/20">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <span className="text-2xl font-bold text-foreground tracking-tight select-none">CareerAI</span>
        </div>

        <h1 className="text-[8rem] font-black text-foreground/5 leading-none select-none">404</h1>
        <div className="-mt-6">
          <h2 className="text-xl font-bold text-foreground mb-3">Page Not Found</h2>
          <p className="text-muted-foreground/80 text-xs mb-8 max-w-xs mx-auto leading-relaxed">
            Looks like this page took a wrong turn or doesn&apos;t exist. Let&apos;s get you back on track.
          </p>
          <Button asChild className="font-semibold cursor-pointer">
            <Link to="/dashboard">
              <Home className="mr-1.5 h-4 w-4" />
              Go to Dashboard
            </Link>
          </Button>
        </div>
      </div>
    </div>
  )
}
export default NotFound
