import PageHeader from "../components/common/PageHeader"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card"
import { Button } from "../components/ui/Button"
import { Input } from "../components/ui/Input"
import { Avatar, AvatarFallback, AvatarImage } from "../components/ui/Avatar"
import { useAuth } from "../context/AuthContext"
import { toast } from "../components/ui/Toast"

export const Profile = () => {
  const { user } = useAuth()

  const handleSave = (e) => {
    e.preventDefault()
    toast.success("Profile details saved successfully!")
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="My Profile"
        description="Configure your personal candidate details and contact information."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Profile" }]}
      />
      <Card className="max-w-xl mx-auto">
        <CardHeader>
          <CardTitle className="text-sm">Candidate Information</CardTitle>
          <CardDescription>Update your personal information shown on generated resumes.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4">
            <div className="flex items-center gap-4 mb-4 select-none">
              <Avatar className="h-16 w-16 bg-primary/20 text-primary font-bold text-lg">
                <AvatarImage src={user?.avatar_url} />
                <AvatarFallback>{user?.full_name?.substring(0, 2) || "AI"}</AvatarFallback>
              </Avatar>
              <div>
                <h4 className="text-sm font-bold text-foreground">{user?.full_name || "Career Candidate"}</h4>
                <p className="text-[10px] text-muted-foreground/80">{user?.email || "candidate@careersaas.com"}</p>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Full Name</label>
              <Input type="text" defaultValue={user?.full_name || "Career Candidate"} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Target Job Title</label>
              <Input type="text" placeholder="e.g. Senior Frontend Architect" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Phone Number</label>
              <Input type="text" placeholder="e.g. +1 (555) 019-2834" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">LinkedIn Profile URL</label>
              <Input type="text" placeholder="e.g. https://linkedin.com/in/username" />
            </div>
            <Button type="submit" className="w-full font-medium cursor-pointer">
              Update Profile Details
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
export default Profile
