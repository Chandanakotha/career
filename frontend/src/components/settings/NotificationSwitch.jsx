// One notification toggle. Saves immediately (a switch that needs a separate
// "save" is a switch people think they already flipped), and reports failure by
// reverting rather than leaving the UI showing a state the server never took.
import { Switch } from "@/components/ui/Switch"

export const NotificationSwitch = ({ option, checked, disabled, onToggle }) => {
  return (
    <div className="flex items-center justify-between gap-4 py-1">
      <div className="min-w-0 space-y-0.5">
        <label htmlFor={`notify-${option.key}`} className="block text-xs font-bold text-foreground">
          {option.label}
        </label>
        <p className="text-[10px] leading-relaxed text-muted-foreground/75">{option.description}</p>
      </div>
      <Switch
        id={`notify-${option.key}`}
        checked={Boolean(checked)}
        disabled={disabled}
        onCheckedChange={(value) => onToggle?.(option.key, value)}
        className="shrink-0 cursor-pointer"
      />
    </div>
  )
}

export default NotificationSwitch
