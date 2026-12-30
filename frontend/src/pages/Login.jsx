import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, Loader2, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { Checkbox } from "../components/ui/Checkbox";
import { toast } from "../components/ui/Toast";

const loginSchema = z.object({
  email: z.string().email("Please enter a valid email address"),
  password: z.string().min(6, "Password must be at least 6 characters"),
  rememberMe: z.boolean().optional(),
});

export const Login = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [apiError, setApiError] = useState("");
  const { loginUser } = useAuth();
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(loginSchema) });

  const rememberMeValue = watch("rememberMe")

  const onSubmit = async (data) => {
    setApiError("");
    try {
      const response = await authService.login(data.email, data.password);
      loginUser(response.access_token, response.user);
      toast.success("Successfully logged in!");
      navigate("/dashboard");
    } catch (err) {
      setApiError(err.message || "");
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
          <CardTitle className="text-lg">Welcome Back</CardTitle>
          <CardDescription>Sign in to continue your career journey</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="login-email" className="block text-xs font-semibold text-muted-foreground/80 mb-1.5">Email Address</label>
              <Input
                id="login-email"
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
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="login-password" className="block text-xs font-semibold text-muted-foreground/80">Password</label>
                <Link to="/forgot-password" className="text-[10px] text-primary hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  {...register("password")}
                  placeholder="••••••••"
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

            <div className="flex items-center gap-2.5 select-none">
              <Checkbox
                id="remember-me"
                checked={rememberMeValue}
                onCheckedChange={(checked) => setValue("rememberMe", !!checked)}
              />
              <label htmlFor="remember-me" className="text-xs text-muted-foreground/80 cursor-pointer">
                Remember me
              </label>
            </div>

            {apiError && (
              <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-3">
                <p className="text-xs text-destructive">{apiError}</p>
              </div>
            )}

            <Button
              id="login-submit"
              type="submit"
              disabled={isSubmitting}
              className="w-full font-semibold cursor-pointer"
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={15} className="animate-spin" />
                  Signing in...
                </>
              ) : (
                "Sign in"
              )}
            </Button>
          </form>

          <Link
            to="/demo"
            className="mt-3 flex h-10 w-full items-center justify-center rounded-lg border border-border text-sm font-semibold text-foreground hover:bg-primary/10"
          >
            Try the demo, no account needed
          </Link>

          <p className="text-center text-xs text-muted-foreground/80 mt-5 select-none">
            Don&apos;t have an account?{" "}
            <Link to="/signup" className="text-primary hover:underline font-semibold">
              Create one
            </Link>
          </p>
        </CardContent>
      </Card>
    </AuthLayout>
  );
};

export default Login;
