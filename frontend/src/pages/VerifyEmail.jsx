import { useState, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Loader2, Sparkles, MailCheck, RefreshCw } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import authService from "../services/authService";
import { AuthLayout } from "../layouts/AuthLayout";
import { Card, CardContent } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { toast } from "../components/ui/Toast";

export const VerifyEmail = () => {
  const [otpDigits, setOtpDigits] = useState(["", "", "", "", "", ""]);
  const [apiError, setApiError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const inputRefs = useRef([]);
  const location = useLocation();
  const navigate = useNavigate();
  const { loginUser } = useAuth();

  const email = location.state?.email || "";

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
    pasted.split("").forEach((char, i) => {
      newDigits[i] = char;
    });
    setOtpDigits(newDigits);
    inputRefs.current[Math.min(pasted.length, 5)]?.focus();
  };

  const handleVerify = async () => {
    const code = otpDigits.join("");
    if (code.length < 6) {
      setApiError("Please enter all 6 digits of the verification code.");
      return;
    }
    setApiError("");
    setIsVerifying(true);
    try {
      const response = await authService.verifyEmail(email, code);
      loginUser(response.access_token, response.user);
      toast.success("Email verified successfully!");
      navigate("/dashboard");
    } catch (err) {
      setApiError(err.message || "Verification failed. Please try again.");
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    setApiError("");
    setSuccessMsg("");
    setIsResending(true);
    try {
      await authService.resendOtp(email);
      setSuccessMsg("A new verification code has been sent to your email.");
      toast.success("Verification code resent!");
      setOtpDigits(["", "", "", "", "", ""]);
      inputRefs.current[0]?.focus();
    } catch (err) {
      setApiError(err.message || "Failed to resend the code. Please try again.");
    } finally {
      setIsResending(false);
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
        <CardContent className="pt-6 text-center">
          <div className="w-14 h-14 bg-primary/10 border border-primary/20 rounded-2xl flex items-center justify-center mx-auto mb-4 text-primary">
            <MailCheck size={28} />
          </div>

          <h2 className="text-lg font-bold text-foreground mb-1 select-none">Check Your Email</h2>
          <p className="text-xs text-muted-foreground/80 mb-1 leading-relaxed select-none">
            We sent a 6-digit verification code to
          </p>
          <p className="text-primary font-semibold text-xs mb-6 truncate max-w-xs mx-auto select-none">
            {email || "your email address"}
          </p>

          {/* OTP Digit Inputs */}
          <div className="flex gap-2 justify-center mb-6" onPaste={handlePaste}>
            {otpDigits.map((digit, i) => (
              <input
                key={i}
                id={`otp-digit-${i}`}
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

          {/* Errors and Success */}
          {apiError && (
            <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-3 mb-4 text-left">
              <p className="text-xs text-destructive leading-relaxed">{apiError}</p>
            </div>
          )}
          {successMsg && (
            <div className="bg-success/10 border border-success/20 rounded-lg p-3 mb-4 text-left">
              <p className="text-xs text-success leading-relaxed">{successMsg}</p>
            </div>
          )}

          {/* Verify Button */}
          <Button
            id="verify-otp-submit"
            onClick={handleVerify}
            disabled={isVerifying}
            className="w-full font-semibold cursor-pointer mb-4"
          >
            {isVerifying ? (
              <>
                <Loader2 size={15} className="animate-spin" />
                Verifying...
              </>
            ) : (
              "Verify Email"
            )}
          </Button>

          {/* Resend Button */}
          <button
            id="resend-otp"
            onClick={handleResend}
            disabled={isResending}
            className="w-full text-muted-foreground/80 hover:text-primary text-xs flex items-center justify-center gap-1.5 py-1 transition-colors disabled:opacity-50 cursor-pointer select-none"
          >
            {isResending ? (
              <>
                <Loader2 size={13} className="animate-spin" />
                Sending...
              </>
            ) : (
              <>
                <RefreshCw size={13} />
                Resend verification code
              </>
            )}
          </button>

          <p className="text-[10px] text-muted-foreground/60 mt-4 select-none">
            Code expires in 10 minutes · Max 5 attempts
          </p>
        </CardContent>
      </Card>
    </AuthLayout>
  );
};

export default VerifyEmail;
