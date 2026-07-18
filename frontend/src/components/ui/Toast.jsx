import { Toaster as HotToaster, toast } from "react-hot-toast"

export const Toaster = () => {
  return (
    <HotToaster
      position="top-right"
      toastOptions={{
        className: "border border-border text-foreground rounded-lg shadow-xl",
        style: {
          background: "#1C2128",
          color: "#F8FAFC",
          borderColor: "#30363D",
          borderRadius: "12px",
          fontSize: "14px",
        },
        success: {
          iconTheme: {
            primary: "#22C55E",
            secondary: "#1C2128",
          },
        },
        error: {
          iconTheme: {
            primary: "#EF4444",
            secondary: "#1C2128",
          },
        },
      }}
    />
  )
}

export { toast }
