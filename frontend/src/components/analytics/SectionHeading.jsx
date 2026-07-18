// Small section heading used between the analytics sections. Keeps the seven
// sections visually separable without nesting every one inside its own card.
export const SectionHeading = ({ icon: Icon, title, description, children }) => {
  return (
    <div className="flex items-end justify-between gap-3 border-b border-border/40 pb-2">
      <div className="min-w-0 space-y-0.5">
        <h3 className="flex items-center gap-2 text-sm font-bold text-foreground">
          {Icon && <Icon className="h-4 w-4 text-primary" />}
          {title}
        </h3>
        {description && (
          <p className="text-[11px] leading-relaxed text-muted-foreground/75">{description}</p>
        )}
      </div>
      {children && <div className="flex shrink-0 items-center gap-2">{children}</div>}
    </div>
  )
}

export default SectionHeading
