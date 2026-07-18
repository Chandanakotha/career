import { cn } from "@/lib/utils"

function Skeleton({ className, ...props }) {
  return (
    <div
      className={cn("animate-shimmer-class rounded-md bg-card border border-border/10", className)}
      {...props}
    />
  )
}

export { Skeleton }
