import { useEffect, useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import Loader from "@/components/common/Loader"
import { useAuth } from "@/context/AuthContext"
import { DEMO_TOKEN, isDemo } from "@/demo/demo"
import authService from "@/services/authService"

// Opens the demo straight away, so /demo can be shared as a link.
const Demo = () => {
  const { loginUser, logoutUser } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState("")

  useEffect(() => {
    // Someone who is already logged in keeps their session.
    if (localStorage.getItem("token") && !isDemo()) {
      navigate("/dashboard", { replace: true })
      return
    }
    localStorage.setItem("token", DEMO_TOKEN)
    authService
      .getCurrentUser(DEMO_TOKEN)
      .then((user) => {
        loginUser(DEMO_TOKEN, user)
        navigate("/dashboard", { replace: true })
      })
      .catch((err) => {
        logoutUser()
        setError(err.message)
      })
    // Runs once, when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (!error) return <Loader fullPage />
  return (
    <p className="p-10 text-center text-foreground">
      {error} <Link to="/login" className="text-primary underline">Go to login</Link>
    </p>
  )
}

export default Demo
