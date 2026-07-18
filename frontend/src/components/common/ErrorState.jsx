import { AlertCircle, RefreshCw } from "lucide-react"
import { Button } from "@/components/ui/Button"

export const ErrorState = ({
  title = "Something went wrong",
  message = "An error occurred while loading this section. Please try again.",
  onRetry,
}) => {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-error/10 bg-error/5 p-8 text-center max-w-md mx-auto my-6 animate-fade-in">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-error/10 text-error border border-error/20 mb-4">
        <AlertCircle className="h-5 w-5" />
      </div>
      <h3 className="text-sm font-bold text-foreground mb-1.5">{title}</h3>
      <p className="text-xs text-muted-foreground/80 max-w-xs mb-5 leading-relaxed">
        {message}
      </p>
      {onRetry && (
        <Button onClick={onRetry} variant="outline" size="sm" className="font-medium border-error/20 text-error hover:bg-error/10 hover:text-error hover:border-error/30 cursor-pointer">
          <RefreshCw className="mr-1.5 h-3.5 w-3.5 animate-spin-hover" />
          Retry
        </Button>
      )}
    </div>
  )
}
export default ErrorState
