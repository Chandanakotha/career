import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2, Sparkles, KeyRound, ArrowLeft } from "lucide-react";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { toast } from "../components/ui/Toast";

const schema = z.object({
  email: z.string().email("Please enter a valid email address"),
  recoveryCode: z.string().min(1, "Please enter your recovery code"),
});

export const ForgotPassword = () => {
  const [apiError, setApiError] = useState("");
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) });

  const onSubmit = async (data) => {
    setApiError("");
    try {
      // No email is sent: the recovery code the user saved at signup is verified
      // directly, returning a short-lived token used to set a new password.
      const { reset_token: resetToken } = await authService.verifyRecoveryCode(
        data.email,
        data.recoveryCode,
      );
      toast.success("Recovery code verified!");
      navigate("/reset-password", { state: { email: data.email, resetToken } });
    } catch (err) {
      setApiError(err.message || "Could not verify your recovery code. Please try again.");
    }
  };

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
          <div className="w-12 h-12 bg-primary/10 border border-primary/20 rounded-2xl flex items-center justify-center mb-3 text-primary">
            <KeyRound size={22} />
          </div>
          <CardTitle className="text-lg">Forgot Password?</CardTitle>
          <CardDescription>
            Enter your email and the recovery code you saved when you signed up. No
            email is needed — you&apos;ll set a new password right away.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="forgot-email" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Email Address</label>
              <Input
                id="forgot-email"
                type="email"
                autoComplete="email"
                {...register("email")}
                placeholder="you@example.com"
              />
              {errors.email && (
                <p className="mt-1 text-[10px] text-destructive">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="forgot-recovery-code" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Recovery Code</label>
              <Input
                id="forgot-recovery-code"
                type="text"
                autoComplete="off"
                autoCapitalize="characters"
                spellCheck={false}
                {...register("recoveryCode")}
                placeholder="XXXX-XXXX-XXXX-XXXX"
                className="font-mono tracking-wider uppercase"
              />
              {errors.recoveryCode && (
                <p className="mt-1 text-[10px] text-destructive">{errors.recoveryCode.message}</p>
              )}
            </div>

            {apiError && (
              <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-3">
                <p className="text-xs text-destructive">{apiError}</p>
              </div>
            )}

            <Button
              id="forgot-password-submit"
              type="submit"
              disabled={isSubmitting}
              className="w-full font-semibold cursor-pointer animate-fade-in"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={15} className="animate-spin" />
                  Verifying...
                </>
              ) : (
                "Verify Recovery Code"
              )}
            </Button>
          </form>

          <p className="mt-4 text-[10px] text-muted-foreground/70 leading-relaxed">
            Lost your recovery code? If you&apos;re still signed in on another device,
            you can generate a new one from Settings → Security.
          </p>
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

export default ForgotPassword;
