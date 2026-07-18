import { Footer } from "@/components/common/Footer"

export const MainLayout = ({ children }) => {
  return (
    <div className="min-h-screen bg-background flex flex-col">
      <main className="flex-1 w-full max-w-6xl mx-auto px-6 py-8 animate-fade-in">
        {children}
      </main>
      <Footer />
    </div>
  )
}
export default MainLayout
