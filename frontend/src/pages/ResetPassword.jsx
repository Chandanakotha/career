import { useState, useRef } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, Loader2, Sparkles, ShieldCheck, ArrowLeft } from "lucide-react";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { toast } from "../components/ui/Toast";

const schema = z.object({
  newPassword: z.string().min(6, "Password must be at least 6 characters"),
  confirmPassword: z.string(),
}).refine((data) => data.newPassword === data.confirmPassword, {
  message: "Passwords do not match",
  path: ["confirmPassword"],
});

export const ResetPassword = () => {
  const [otpDigits, setOtpDigits] = useState(["", "", "", "", "", ""]);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [apiError, setApiError] = useState("");
  const [success, setSuccess] = useState(false);
  const inputRefs = useRef([]);
  const location = useLocation();
  const navigate = useNavigate();
  const email = location.state?.email || "";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) });

  const handleDigitChange = (index, value) => {
    if (!/^\d?$/.test(value)) return;
    const newDigits = [...otpDigits];
    newDigits[index] = value;
    setOtpDigits(newDigits);
    if (value && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index, e) => {
    if (e.key === "Backspace" && !otpDigits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  };

  const handlePaste = (e) => {
    e.preventDefault();
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    const newDigits = [...otpDigits];
    pasted.split("").forEach((char, i) => { newDigits[i] = char; });
    setOtpDigits(newDigits);
    inputRefs.current[Math.min(pasted.length, 5)]?.focus();
  };

  const onSubmit = async (data) => {
    const code = otpDigits.join("");
    if (code.length < 6) {
      setApiError("Please enter the complete 6-digit reset code.");
      return;
    }
    setApiError("");
    try {
      await authService.resetPassword(email, code, data.newPassword);
      toast.success("Password successfully reset!");
      setSuccess(true);
    } catch (err) {
      setApiError(err.message || "Password reset failed. Please try again.");
    }
  };

  if (success) {
    return (
      <AuthLayout>
        <Card className="text-center">
          <CardContent className="pt-6">
            <div className="w-14 h-14 bg-success/15 border border-success/25 rounded-2xl flex items-center justify-center mx-auto mb-4 text-success">
              <ShieldCheck size={28} />
            </div>
            <h2 className="text-lg font-bold text-foreground mb-1 select-none">Password Reset!</h2>
            <p className="text-xs text-muted-foreground/80 mb-6 max-w-xs mx-auto leading-relaxed">
              Your password has been successfully updated. You can now sign in.
            </p>
            <Button
              onClick={() => navigate("/login")}
              className="w-full font-semibold cursor-pointer animate-fade-in"
            >
              Sign in now
            </Button>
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
          <CardTitle className="text-lg">Reset Password</CardTitle>
          <CardDescription>
            Enter the code sent to <span className="text-primary font-semibold">{email || "your email"}</span> and choose a new password.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {/* OTP input */}
            <div>
              <label className="block text-xs font-semibold text-muted-foreground/80 mb-2">6-Digit Reset Code</label>
              <div className="flex gap-2" onPaste={handlePaste}>
                {otpDigits.map((digit, i) => (
                  <input
                    key={i}
                    id={`reset-otp-digit-${i}`}
                    ref={(el) => (inputRefs.current[i] = el)}
                    type="text"
                    inputMode="numeric"
                    maxLength={1}
                    value={digit}
                    onChange={(e) => handleDigitChange(i, e.target.value)}
                    onKeyDown={(e) => handleKeyDown(i, e)}
                    className="w-full h-11 text-center text-lg font-bold bg-card border border-border text-foreground rounded-lg focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary/50 transition-all duration-150"
                  />
                ))}
              </div>
            </div>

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
