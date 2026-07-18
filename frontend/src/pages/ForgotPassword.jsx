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
});

export const ForgotPassword = () => {
  const [apiError, setApiError] = useState("");
  const [success, setSuccess] = useState(false);
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) });

  const onSubmit = async (data) => {
    setApiError("");
    try {
      await authService.forgotPassword(data.email);
      toast.success("Reset code sent to email!");
      setSuccess(true);
    } catch (err) {
      setApiError(err.message || "Failed to send reset code. Please try again.");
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
        {!success ? (
          <>
            <CardHeader>
              <CardTitle className="text-lg">Forgot Password?</CardTitle>
              <CardDescription>
                Enter your email address and we&apos;ll send you a password reset code.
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
                      Sending code...
                    </>
                  ) : (
                    "Send Reset Code"
                  )}
                </Button>
              </form>
            </CardContent>
          </>
        ) : (
          <CardContent className="pt-6 text-center">
            <div className="w-14 h-14 bg-success/15 border border-success/25 rounded-2xl flex items-center justify-center mx-auto mb-4 text-success">
              <KeyRound size={26} />
            </div>
            <h2 className="text-lg font-bold text-foreground mb-1 select-none">Code Sent!</h2>
            <p className="text-xs text-muted-foreground/80 mb-6 max-w-xs mx-auto leading-relaxed">
              Check your inbox at <span className="text-primary font-semibold">{getValues("email")}</span> for the reset code.
            </p>
            <Button
              id="goto-reset-password"
              onClick={() => navigate("/reset-password", { state: { email: getValues("email") } })}
              className="w-full font-semibold cursor-pointer"
            >
              Enter Reset Code
            </Button>
          </CardContent>
        )}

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
  )
}

export default ForgotPassword;
