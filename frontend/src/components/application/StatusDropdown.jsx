// Status dropdown — change an application's status at any time.
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { APPLICATION_STATUSES } from "@/constants/api"

export const StatusDropdown = ({ value, onChange, className }) => (
  <Select value={value} onValueChange={onChange}>
    <SelectTrigger className={className || "h-9 w-[190px]"}>
      <SelectValue placeholder="Status" />
    </SelectTrigger>
    <SelectContent>
      {APPLICATION_STATUSES.map((s) => (
        <SelectItem key={s} value={s}>{s}</SelectItem>
      ))}
    </SelectContent>
  </Select>
)

export default StatusDropdown
