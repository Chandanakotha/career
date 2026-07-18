// Application route paths, referenced by navigation and links.
export const ROUTES = {
  dashboard: "/dashboard",
  resume: "/resume",
  resumeUpload: "/resume/upload",
  resumeDetails: (id = ":id") => `/resume/${id}`,
  resumePreview: (id = ":id") => `/resume/${id}/preview`,
  atsChecker: "/ats-checker",
  resumeBuilder: "/resume-builder",
  jdMatching: "/jd-matching",
  jdUpload: "/jd-matching/upload",
  applications: "/applications",
  coldEmails: "/cold-emails",
  analytics: "/analytics",
  settings: "/settings",
  profile: "/profile",
  help: "/help",
  login: "/login",
}
