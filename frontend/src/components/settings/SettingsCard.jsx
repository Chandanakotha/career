// Shared shell for a settings section. Keeps the nine sections visually
// consistent and gives each one a stable anchor for the side navigation.
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

export const SettingsCard = ({ id, icon: Icon, title, description, tone = "default", children, footer }) => {
  return (
    <Card
      id={id}
      className={cn("scroll-mt-24", tone === "danger" && "border-error/30 bg-error/[0.02]")}
    >
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          {Icon && (
            <Icon className={cn("h-4 w-4", tone === "danger" ? "text-error" : "text-primary")} />
          )}
          {title}
        </CardTitle>
        {description && <CardDescription className="text-xs">{description}</CardDescription>}
      </CardHeader>
      <CardContent className="space-y-4">
        {children}
        {footer}
      </CardContent>
    </Card>
  )
}

export default SettingsCard
