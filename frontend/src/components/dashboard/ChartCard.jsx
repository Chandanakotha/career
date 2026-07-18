// Wrapper card for a single chart with a title, optional description and footer.
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"

export const ChartCard = ({ title, description, icon: Icon, children, footer }) => {
  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          {Icon && <Icon className="h-4 w-4 text-primary" />}
          {title}
        </CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent className="space-y-3">
        {children}
        {footer}
      </CardContent>
    </Card>
  )
}

export default ChartCard
