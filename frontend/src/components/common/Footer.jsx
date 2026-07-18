
export const Footer = () => {
  return (
    <footer className="border-t border-border bg-sidebar/20 py-4 px-6 text-center text-xs text-muted-foreground/60 select-none">
      <div className="flex flex-col sm:flex-row items-center justify-between gap-2">
        <p>&copy; {new Date().getFullYear()} CareerAI. All rights reserved.</p>
        <div className="flex gap-4">
          <a href="#privacy" className="hover:text-foreground transition-colors">Privacy Policy</a>
          <a href="#terms" className="hover:text-foreground transition-colors">Terms of Service</a>
          <a href="#support" className="hover:text-foreground transition-colors">Contact Support</a>
        </div>
      </div>
    </footer>
  )
}
export default Footer
