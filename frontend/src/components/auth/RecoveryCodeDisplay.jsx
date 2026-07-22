import { useState } from "react";
import { Copy, Check, Download, ShieldCheck } from "lucide-react";
import { Button } from "../ui/Button";
import { toast } from "../ui/Toast";

/**
 * Shows a one-time recovery code prominently with copy/download and an explicit
 * "I have saved it" acknowledgement before the user may continue. Used after
 * signup and after a recovery-based password reset (rotated code).
 */
export const RecoveryCodeDisplay = ({
  code,
  onContinue,
  continueLabel = "Continue",
  title = "Save your recovery code",
  description = "This is the only time you'll see this code. You'll need it to reset your password without email. Store it somewhere safe.",
}) => {
  const [copied, setCopied] = useState(false);
  const [acknowledged, setAcknowledged] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      toast.success("Recovery code copied");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Could not copy. Please select and copy it manually.");
    }
  };

  const download = () => {
    const blob = new Blob(
      [`CareerAI recovery code\n\n${code}\n\nKeep this safe. It is required to reset your password without email.\n`],
      { type: "text/plain" },
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "careerai-recovery-code.txt";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="text-center">
      <div className="w-14 h-14 bg-success/15 border border-success/25 rounded-2xl flex items-center justify-center mx-auto mb-4 text-success">
        <ShieldCheck size={28} />
      </div>
      <h2 className="text-lg font-bold text-foreground mb-1 select-none">{title}</h2>
      <p className="text-xs text-muted-foreground/80 mb-5 max-w-xs mx-auto leading-relaxed">
        {description}
      </p>

      <div className="bg-card border-2 border-dashed border-primary/30 rounded-xl p-4 mb-3">
        <code
          id="recovery-code-value"
          className="block text-lg font-mono font-bold tracking-widest text-foreground break-all select-all"
        >
          {code}
        </code>
      </div>

      <div className="flex gap-2 mb-5">
        <Button type="button" variant="outline" onClick={copy} className="flex-1 cursor-pointer">
          {copied ? <Check size={15} /> : <Copy size={15} />}
          {copied ? "Copied" : "Copy"}
        </Button>
        <Button type="button" variant="outline" onClick={download} className="flex-1 cursor-pointer">
          <Download size={15} />
          Download
        </Button>
      </div>

      <label className="flex items-start gap-2 text-left mb-5 cursor-pointer select-none">
        <input
          id="recovery-code-ack"
          type="checkbox"
          checked={acknowledged}
          onChange={(e) => setAcknowledged(e.target.checked)}
          className="mt-0.5 h-4 w-4 rounded border-border accent-primary cursor-pointer"
        />
        <span className="text-xs text-muted-foreground/90 leading-relaxed">
          I have saved my recovery code somewhere safe.
        </span>
      </label>

      <Button
        id="recovery-code-continue"
        type="button"
        disabled={!acknowledged}
        onClick={onContinue}
        className="w-full font-semibold cursor-pointer"
      >
        {continueLabel}
      </Button>
    </div>
  );
};

export default RecoveryCodeDisplay;
