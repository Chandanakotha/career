import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, Loader2, Sparkles, UserPlus } from "lucide-react";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { toast } from "../components/ui/Toast";

const signupSchema = z.object({
  fullName: z.string().min(2, "Full name must be at least 2 characters").max(100),
  email: z.string().email("Please enter a valid email address"),
  password: z.string().min(6, "Password must be at least 6 characters"),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords do not match",
  path: ["confirmPassword"],
});

export const Signup = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [apiError, setApiError] = useState("");
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(signupSchema) });

  const onSubmit = async (data) => {
    setApiError("");
    try {
      await authService.signup(data.fullName, data.email, data.password);
      toast.success("Verification code sent to email!");
      navigate("/verify-email", { state: { email: data.email } });
    } catch (err) {
      setApiError(err.message || "Registration failed. Please try again.");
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
          <CardTitle className="text-lg">Create Account</CardTitle>
          <CardDescription>Start your AI-powered career journey today</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="signup-fullname" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Full Name</label>
              <Input
                id="signup-fullname"
                type="text"
                autoComplete="name"
                {...register("fullName")}
                placeholder="John Doe"
              />
              {errors.fullName && (
                <p className="mt-1 text-[10px] text-destructive">{errors.fullName.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="signup-email" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Email Address</label>
              <Input
                id="signup-email"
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
              <label htmlFor="signup-password" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Password</label>
              <div className="relative">
                <Input
                  id="signup-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  {...register("password")}
                  placeholder="Min. 6 characters"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground/60 hover:text-foreground cursor-pointer"
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1 text-[10px] text-destructive">{errors.password.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="signup-confirm-password" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Confirm Password</label>
              <div className="relative">
                <Input
                  id="signup-confirm-password"
                  type={showConfirm ? "text" : "password"}
                  autoComplete="new-password"
                  {...register("confirmPassword")}
                  placeholder="Repeat your password"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm(!showConfirm)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground/60 hover:text-foreground cursor-pointer"
                  aria-label="Toggle confirm password visibility"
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
              id="signup-submit"
              type="submit"
              disabled={isSubmitting}
              className="w-full font-semibold cursor-pointer animate-fade-in"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={15} className="animate-spin" />
                  Creating account...
                </>
              ) : (
                <>
                  <UserPlus className="mr-1.5 h-4 w-4" />
                  Create Account
                </>
              )}
            </Button>
          </form>

          <p className="text-center text-xs text-muted-foreground/80 mt-5 select-none">
            Already have an account?{" "}
            <Link to="/login" className="text-primary hover:underline font-semibold">
              Sign in
            </Link>
          </p>
        </CardContent>
      </Card>
    </AuthLayout>
  )
}

export default Signup;
