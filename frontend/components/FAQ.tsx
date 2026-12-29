import C from "@/styles/colors";
import * as AccordionPrimitive from "@radix-ui/react-accordion";
import Section from "./Section";
import SectionLabel from "./SectionLabel";
import SectionTitle from "./SectionTitle";
import GradText from "./GradText";
import { FONT_UI } from "@/styles/fonts";
import { ChevronDown } from "lucide-react";
import { RETENTION, UPLOAD_MAX_HOURS } from "@/lib/legal";
import { isServiceLaunched } from "@/lib/launch";

const FAQS = [
  {
    q: "Are my photos private?",
    a: `Yes. Your photos are stored privately, encrypted in transit and at rest, and are only shared with the AI provider that generates your image. We never sell them or use them to train AI models. Uploaded photos are deleted as soon as your generation finishes (at most ${UPLOAD_MAX_HOURS} hours after upload), and generated images after ${RETENTION.generatedDays} days.`,
  },
  {
    q: "Can I delete my data?",
    a: "Absolutely. You can permanently delete your account at any time. This erases your account data and removes every photo and generated image we store for you. See our Privacy Policy for details.",
  },
  {
    q: "How long do transformations take?",
    a: "Most transformations complete in 10–30 seconds depending on complexity. Professional photo generation may take up to 60 seconds for the highest quality output.",
  },
  {
    q: "Does it work for everyone?",
    a: "Révéla is designed to work across all skin tones, face shapes, ages, and genders. Our AI models are trained on diverse datasets to ensure beautiful, accurate results for everyone.",
  },
  // About the AI Stylist: shown only once it launches
  ...(isServiceLaunched("ai-stylist")
    ? [
        {
          q: "Are the recommendations personalized?",
          a: "Yes. The AI Stylist learns your preferences, body type, lifestyle, and goals over time to deliver increasingly personalized advice the more you use it.",
        },
      ]
    : []),
  {
    q: "Can I use Révéla on mobile devices?",
    a: "Révéla is fully responsive and optimized for mobile. A native iOS and Android app is coming soon with camera integration for real-time previews.",
  },
];

function FAQ() {
  return (
    <div style={{ background: C.surface, borderTop: `1px solid ${C.border}` }}>
      <Section className="py-24 max-w-3xl">
        <div className="text-center mb-12">
          <SectionLabel>FAQ</SectionLabel>
          <SectionTitle center>
            Common <GradText>Questions</GradText>
          </SectionTitle>
        </div>

        <AccordionPrimitive.Root
          type="single"
          collapsible
          className="space-y-3"
        >
          {FAQS.map(({ q, a }, i) => (
            <AccordionPrimitive.Item
              key={i}
              value={`item-${i}`}
              className="rounded-2xl overflow-hidden"
              style={{ border: `1px solid ${C.border}`, background: C.glass }}
            >
              <AccordionPrimitive.Header>
                <AccordionPrimitive.Trigger
                  className="group flex w-full items-center justify-between px-6 py-4 text-left text-sm font-semibold transition-colors"
                  style={{
                    fontFamily: FONT_UI,
                    color: C.text,
                    background: "transparent",
                    border: "none",
                    cursor: "pointer",
                  }}
                >
                  {q}
                  <ChevronDown
                    size={15}
                    className="shrink-0 ml-4 transition-transform duration-200 group-data-[state=open]:rotate-180"
                    style={{ color: C.muted }}
                  />
                </AccordionPrimitive.Trigger>
              </AccordionPrimitive.Header>
              <AccordionPrimitive.Content
                className="overflow-hidden"
                style={{ fontSize: 0 }}
              >
                <p
                  className="px-6 pb-5 text-sm leading-relaxed"
                  style={{ fontFamily: FONT_UI, color: C.muted }}
                >
                  {a}
                </p>
              </AccordionPrimitive.Content>
            </AccordionPrimitive.Item>
          ))}
        </AccordionPrimitive.Root>
      </Section>
    </div>
  );
}

export default FAQ;
