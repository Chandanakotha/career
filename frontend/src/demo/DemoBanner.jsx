import { useNavigate } from "react-router-dom"
import { useAuth } from "@/context/AuthContext"
import { isDemo } from "./demo"

export const DemoBanner = () => {
  const { logoutUser } = useAuth()
  const navigate = useNavigate()
  if (!isDemo()) return null

  const leave = () => {
    logoutUser()
    navigate("/signup")
  }

  return (
    <div role="note" className="mb-6 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-primary/30 bg-primary/10 px-4 py-2.5 text-sm text-foreground">
      <span><strong>Demo:</strong> sample data for a made-up person. Changes are not saved.</span>
      <button type="button" onClick={leave} className="font-semibold text-primary hover:underline cursor-pointer">
        Create an account
      </button>
    </div>
  )
}
