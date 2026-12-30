import React from "react"
import { Breadcrumb, BreadcrumbList, BreadcrumbItem, BreadcrumbLink, BreadcrumbPage, BreadcrumbSeparator } from "@/components/ui/Breadcrumb"

export const PageHeader = ({ title, description, items = [], children }) => {
  return (
    <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between border-b border-border/40 pb-5 mb-6">
      <div className="flex flex-col gap-1">
        {items.length > 0 && (
          <Breadcrumb className="mb-1">
            <BreadcrumbList>
              {items.map((item, idx) => (
                <React.Fragment key={idx}>
                  <BreadcrumbItem>
                    {item.path ? (
                      <BreadcrumbLink href={item.path}>{item.label}</BreadcrumbLink>
                    ) : (
                      <BreadcrumbPage>{item.label}</BreadcrumbPage>
                    )}
                  </BreadcrumbItem>
                  {idx < items.length - 1 && <BreadcrumbSeparator />}
                </React.Fragment>
              ))}
            </BreadcrumbList>
          </Breadcrumb>
        )}
        <h2 className="text-xl font-bold tracking-tight text-foreground select-none">{title}</h2>
        {description && (
          <p className="text-xs text-muted-foreground/80 leading-relaxed select-none">{description}</p>
        )}
      </div>
      {children && (
        <div className="flex flex-wrap items-center gap-2 mt-2 md:mt-0">{children}</div>
      )}
    </div>
  )
}
export default PageHeader
