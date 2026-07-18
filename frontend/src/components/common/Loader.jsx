import { Spinner } from "@/components/ui/Spinner"

export const Loader = ({ fullPage = false }) => {
  if (fullPage) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-xs">
        <div className="flex flex-col items-center gap-3">
          <Spinner size="lg" />
          <p className="text-xs text-muted-foreground/80 animate-pulse font-medium">Loading CareerAI...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex h-32 w-full items-center justify-center">
      <Spinner size="md" />
    </div>
  )
}
export default Loader
