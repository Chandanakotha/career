import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, Loader2, Sparkles, ArrowLeft, KeyRound } from "lucide-react";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { toast } from "../components/ui/Toast";
import { RecoveryCodeDisplay } from "../components/auth/RecoveryCodeDisplay";

const schema = z.object({
  newPassword: z.string().min(6, "Password must be at least 6 characters"),
  confirmPassword: z.string(),
}).refine((data) => data.newPassword === data.confirmPassword, {
  message: "Passwords do not match",
  path: ["confirmPassword"],
});

export const ResetPassword = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [apiError, setApiError] = useState("");
  const [newRecoveryCode, setNewRecoveryCode] = useState("");
  const location = useLocation();
  const navigate = useNavigate();
  const email = location.state?.email || "";
  const resetToken = location.state?.resetToken || "";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) });

  const onSubmit = async (data) => {
    setApiError("");
    try {
      const { recovery_code: rotatedCode } = await authService.resetPasswordWithRecovery(
        resetToken,
        data.newPassword,
      );
      toast.success("Password successfully reset!");
      setNewRecoveryCode(rotatedCode);
    } catch (err) {
      setApiError(err.message || "Password reset failed. Please try again.");
    }
  };

  // No token in state means the user landed here without verifying a recovery
  // code first — send them back to start the flow.
  if (!resetToken) {
    return (
      <AuthLayout>
        <Card className="text-center">
          <CardContent className="pt-6">
            <div className="w-14 h-14 bg-primary/10 border border-primary/20 rounded-2xl flex items-center justify-center mx-auto mb-4 text-primary">
              <KeyRound size={26} />
            </div>
            <h2 className="text-lg font-bold text-foreground mb-1 select-none">Start with your recovery code</h2>
            <p className="text-xs text-muted-foreground/80 mb-6 max-w-xs mx-auto leading-relaxed">
              To reset your password, first verify your email and recovery code.
            </p>
            <Button onClick={() => navigate("/forgot-password")} className="w-full font-semibold cursor-pointer">
              Go to recovery
            </Button>
          </CardContent>
        </Card>
      </AuthLayout>
    );
  }

  if (newRecoveryCode) {
    return (
      <AuthLayout>
        <Card>
          <CardContent className="pt-6">
            <RecoveryCodeDisplay
              code={newRecoveryCode}
              title="Password reset — save your new code"
              description="Your password is updated and all sessions were signed out. Here is your new recovery code — the old one no longer works. Save it before continuing."
              continueLabel="Sign in now"
              onContinue={() => navigate("/login")}
            />
          </CardContent>
        </Card>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout>
      <div className="flex items-center justify-center gap-3 mb-8">
        <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shadow-lg shadow-primary/20">
          <Sparkles className="h-5 w-5 text-white" />
        </div>
        <span className="text-2xl font-bold text-foreground tracking-tight select-none">CareerAI</span>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Set a New Password</CardTitle>
          <CardDescription>
            Recovery code verified for <span className="text-primary font-semibold">{email || "your account"}</span>. Choose a new password.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {/* New password */}
            <div>
              <label htmlFor="reset-new-password" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">New Password</label>
              <div className="relative">
                <Input
                  id="reset-new-password"
                  type={showPassword ? "text" : "password"}
                  {...register("newPassword")}
                  placeholder="Min. 6 characters"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground/60 hover:text-foreground cursor-pointer"
                >
                  {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
              {errors.newPassword && (
                <p className="mt-1 text-[10px] text-destructive">{errors.newPassword.message}</p>
              )}
            </div>

            {/* Confirm password */}
            <div>
              <label htmlFor="reset-confirm-password" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Confirm New Password</label>
              <div className="relative">
                <Input
                  id="reset-confirm-password"
                  type={showConfirm ? "text" : "password"}
                  {...register("confirmPassword")}
                  placeholder="Repeat your new password"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm(!showConfirm)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground/60 hover:text-foreground cursor-pointer"
                >
                  {showConfirm ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
              {errors.confirmPassword && (
                <p className="mt-1 text-[10px] text-destructive">{errors.confirmPassword.message}</p>
              )}
            </div>

            {apiError && (
              <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-3">
                <p className="text-xs text-destructive">{apiError}</p>
              </div>
            )}

            <Button
              id="reset-password-submit"
              type="submit"
              disabled={isSubmitting}
              className="w-full font-semibold cursor-pointer animate-fade-in"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={15} className="animate-spin" />
                  Resetting...
                </>
              ) : (
                "Reset Password"
              )}
            </Button>
          </form>
        </CardContent>
        <div className="pb-6 px-6">
          <Link
            to="/login"
            className="flex items-center justify-center gap-1.5 text-xs text-muted-foreground/80 hover:text-foreground transition-colors mt-2 select-none"
          >
            <ArrowLeft size={13} />
            Back to sign in
          </Link>
        </div>
      </Card>
    </AuthLayout>
  );
};

export default ResetPassword;
