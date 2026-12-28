import C from "@/styles/colors";
import { FONT_DISPLAY, FONT_UI } from "@/styles/fonts";
import Section from "@/components/Section";
import { LEGAL } from "@/lib/legal";

export interface LegalSection {
  id: string;
  title: string;
  body: React.ReactNode;
}

interface LegalPageProps {
  title: string;
  intro: React.ReactNode;
  sections: LegalSection[];
}

export default function LegalPage({ title, intro, sections }: LegalPageProps) {
  return (
    <main className="bg-bg min-h-screen" style={{ fontFamily: FONT_UI }}>
      <Section className="py-16 max-w-3xl">
        <h1
          style={{
            fontFamily: FONT_DISPLAY,
            fontWeight: 700,
            fontSize: "clamp(2.25rem, 5vw, 3rem)",
            color: C.text,
            lineHeight: 1.1,
          }}
        >
          {title}
        </h1>
        <p className="mt-3 text-sm" style={{ color: C.muted }}>
          Last updated: {LEGAL.lastUpdated}
        </p>
        <div
          className="mt-8 text-[15px] leading-relaxed space-y-4"
          style={{ color: C.text }}
        >
          {intro}
        </div>

        <nav
          aria-label="Contents"
          className="mt-10 rounded-2xl p-5"
          style={{ background: C.glass, border: `1px solid ${C.border}` }}
        >
          <p
            className="text-xs font-bold uppercase tracking-widest mb-3"
            style={{ color: C.text }}
          >
            Contents
          </p>
          <ol className="list-decimal pl-5 space-y-1.5 text-sm">
            {sections.map((s) => (
              <li key={s.id} style={{ color: C.muted }}>
                <a href={`#${s.id}`} className="hover:text-text">
                  {s.title}
                </a>
              </li>
            ))}
          </ol>
        </nav>

        {sections.map((s, i) => (
          <section key={s.id} id={s.id} className="mt-12 scroll-mt-24">
            <h2
              className="text-xl font-bold"
              style={{ color: C.text }}
            >
              {i + 1}. {s.title}
            </h2>
            <div
              className="legal-body mt-4 text-[15px] leading-relaxed space-y-4"
              style={{ color: "rgba(245,241,255,0.78)" }}
            >
              {s.body}
            </div>
          </section>
        ))}
      </Section>
    </main>
  );
}
