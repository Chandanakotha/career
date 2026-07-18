import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ThemeWrapper } from "./components/common/ThemeWrapper";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";
import { Toaster } from "./components/ui/Toast";
import Loader from "./components/common/Loader";

// Lazy-loaded pages for code-splitting
const Login = lazy(() => import("./pages/Login"));
const Signup = lazy(() => import("./pages/Signup"));
const VerifyEmail = lazy(() => import("./pages/VerifyEmail"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const ResetPassword = lazy(() => import("./pages/ResetPassword"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Resume = lazy(() => import("./pages/Resume"));
const ResumeUpload = lazy(() => import("./pages/ResumeUpload"));
const ResumeDetails = lazy(() => import("./pages/ResumeDetails"));
const ResumePreview = lazy(() => import("./pages/ResumePreview"));
const ATSChecker = lazy(() => import("./pages/ATSChecker"));
const ResumeBuilder = lazy(() => import("./pages/ResumeBuilder"));
const JDMatching = lazy(() => import("./pages/JDMatching"));
const JDUpload = lazy(() => import("./pages/JDUpload"));
const JDAnalysis = lazy(() => import("./pages/JDAnalysis"));
const Applications = lazy(() => import("./pages/Applications"));
const ColdEmails = lazy(() => import("./pages/ColdEmails"));
const EmailCampaign = lazy(() => import("./pages/EmailCampaign"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Settings = lazy(() => import("./pages/Settings"));
const Profile = lazy(() => import("./pages/Profile"));
const Help = lazy(() => import("./pages/Help"));
const NotFound = lazy(() => import("./pages/NotFound"));

function App() {
  return (
    <AuthProvider>
      <ThemeWrapper>
        <BrowserRouter>
          <Suspense fallback={<Loader fullPage />}>
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />

              {/* Protected routes wrapped in DashboardLayout */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Dashboard />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/resume"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Resume />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/resume/upload"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResumeUpload />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/resume/:id"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResumeDetails />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/resume/:id/preview"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResumePreview />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/ats-checker"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ATSChecker />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/resume-builder"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ResumeBuilder />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/jd-matching"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <JDMatching />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/jd-matching/upload"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <JDUpload />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/jd-matching/:id"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <JDAnalysis />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/applications"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Applications />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/cold-emails"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <ColdEmails />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/cold-emails/campaign"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <EmailCampaign />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/analytics"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Analytics />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/settings"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Settings />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Profile />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />
              <Route
                path="/help"
                element={
                  <ProtectedRoute>
                    <DashboardLayout>
                      <Help />
                    </DashboardLayout>
                  </ProtectedRoute>
                }
              />

              {/* Default redirect */}
              <Route path="/" element={<Navigate to="/dashboard" replace />} />

              {/* 404 */}
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
        <Toaster />
      </ThemeWrapper>
    </AuthProvider>
  );
}

export default App;