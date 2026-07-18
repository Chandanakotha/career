import PageHeader from "../components/common/PageHeader"
import { Accordion, AccordionItem, AccordionTrigger, AccordionContent } from "../components/ui/Accordion"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card"

export const Help = () => {
  const faqs = [
    { q: "How does the ATS score scanner work?", a: "Our system parses the text of your uploaded resume and checks details against key job descriptions. It isolates missing core skills and passive verbs using NLP algorithms." },
    { q: "What formats can I upload for resumes?", a: "We support PDF and DOCX files. Make sure the text is selectable and not scanned images to guarantee parsing results." },
    { q: "Can I manage cold outreach campaigns?", a: "Yes. In the Cold Emails tab, you can customize templates and track emails sent directly to hiring managers, detailing responses, opens and dates." },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Help & Support"
        description="Browse frequently asked questions and guides on optimizing your job search."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Help" }]}
      />
      <Card className="max-w-xl mx-auto">
        <CardHeader>
          <CardTitle className="text-sm">Frequently Asked Questions</CardTitle>
          <CardDescription>Common guides and instructions on operating CareerAI.</CardDescription>
        </CardHeader>
        <CardContent>
          <Accordion type="single" collapsible className="w-full">
            {faqs.map((faq, idx) => (
              <AccordionItem key={idx} value={`item-${idx}`}>
                <AccordionTrigger>{faq.q}</AccordionTrigger>
                <AccordionContent>{faq.a}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </CardContent>
      </Card>
    </div>
  )
}
export default Help
