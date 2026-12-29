import type { Metadata } from "next";
import Link from "next/link";
import LegalPage, { LegalSection } from "@/components/legal/LegalPage";
import { LEGAL, RETENTION } from "@/lib/legal";

export const metadata: Metadata = {
  title: "Terms of Service — Révéla",
  description: "The rules for using Révéla and the photos you upload.",
};

const mail = (
  <a href={`mailto:${LEGAL.contactEmail}`}>{LEGAL.contactEmail}</a>
);

const sections: LegalSection[] = [
  {
    id: "agreement",
    title: "Agreement",
    body: (
      <p>
        These terms are an agreement between you and {LEGAL.companyName}{" "}
        (&quot;Révéla&quot;, &quot;we&quot;). By creating an account or using
        the service you accept them. If you do not agree, do not use Révéla.
      </p>
    ),
  },
  {
    id: "eligibility",
    title: "Who can use Révéla",
    body: (
      <p>
        You must be at least {LEGAL.minimumAge} years old and able to enter a
        binding contract. You are responsible for keeping your password
        secure and for everything done with your account.
      </p>
    ),
  },
  {
    id: "your-photos",
    title: "Your photos and your right to use them",
    body: (
      <>
        <p>
          Before each generation you must confirm that you have the right to
          use the photo you upload. By doing so you promise that:
        </p>
        <ul>
          <li>
            the photo shows only you, or every person shown in it has given
            you permission to upload it and to have it edited by AI;
          </li>
          <li>no one in the photo is under {LEGAL.minimumAge};</li>
          <li>
            you own the photo or have the rights needed to use it (for
            example, it is not someone else&apos;s copyrighted work used
            without a licence).
          </li>
        </ul>
        <p>
          You remain the owner of your photos. You give us a limited licence
          to store and process them, and to send them to our service
          providers, only to provide the service to you and only for as long
          as described in our{" "}
          <Link href="/privacy#retention">Privacy Policy</Link>. We do not use
          your photos to train AI models.
        </p>
      </>
    ),
  },
  {
    id: "acceptable-use",
    title: "What you must not do",
    body: (
      <>
        <p>You must not use Révéla to create or share images that:</p>
        <ul>
          <li>show a person without their consent, or show a minor;</li>
          <li>
            are sexual or nude, or depict violence, harassment or hate;
          </li>
          <li>
            impersonate someone or are meant to deceive people into thinking
            an event really happened (for example, fake evidence, fraud or
            political disinformation);
          </li>
          <li>
            infringe someone&apos;s privacy, image rights, copyright or
            trademarks, or break any law.
          </li>
        </ul>
        <p>
          You must also not try to break, overload or reverse-engineer the
          service, or access other users&apos; data. We may remove content and
          suspend or close accounts that break these rules, and report
          illegal content to the authorities.
        </p>
      </>
    ),
  },
  {
    id: "generated-images",
    title: "Generated images",
    body: (
      <>
        <p>
          As between you and us, you may use the images you generate for any
          lawful purpose, subject to these terms and to the rights of the
          people shown in them. Results are created by AI: they may be
          inaccurate or unexpected, and similar results may be generated for
          other users.
        </p>
        <p>
          Generated images are deleted automatically{" "}
          {RETENTION.generatedDays} days after they are created. Download any
          image you want to keep.
        </p>
      </>
    ),
  },
  {
    id: "tokens",
    title: "Tokens and payments",
    body: (
      <p>
        Each generation costs tokens. If a
        generation fails, the tokens it used are refunded to your balance.
        Tokens have no cash value and cannot be transferred. {/* TODO(legal): add prices, billing, refunds and withdrawal rights once payments go live. */}
      </p>
    ),
  },
  {
    id: "termination",
    title: "Closing your account",
    body: (
      <p>
        You can delete your account at any time; we then delete your data as
        described in the{" "}
        <Link href="/privacy#retention">Privacy Policy</Link>. We may suspend
        or close your account if you break these terms, with notice where
        reasonably possible.
      </p>
    ),
  },
  {
    id: "disclaimers",
    title: "Disclaimers and liability",
    body: (
      <>
        <p>
          The service is provided &quot;as is&quot;. To the extent the law
          allows, we do not guarantee that it will be uninterrupted or
          error-free, or that results will meet your expectations.
        </p>
        <p>
          To the extent the law allows, we are not liable for indirect or
          consequential losses, and our total liability is limited to the
          amount you paid us in the 12 months before the claim. Nothing in
          these terms limits rights you have as a consumer that cannot be
          limited by contract.
        </p>
        <p>
          You are responsible for the photos you upload and for how you use
          the results, and you agree to compensate us for claims caused by
          your breach of these terms.
        </p>
      </>
    ),
  },
  {
    id: "law",
    title: "Governing law",
    body: (
      <p>
        These terms are governed by the laws of {LEGAL.governingLaw}. If you
        are a consumer, you also keep the protection of the mandatory laws of
        the country where you live and may bring claims in its courts.
      </p>
    ),
  },
  {
    id: "changes",
    title: "Changes and contact",
    body: (
      <p>
        We may update these terms. If a change is significant, we will tell
        you before it takes effect; continuing to use Révéla after that means
        you accept the new terms. Questions: {mail}.
      </p>
    ),
  },
];

export default function TermsPage() {
  return (
    <LegalPage
      title="Terms of Service"
      intro={
        <p>
          These terms explain the rules for using Révéla, including what you
          promise about the photos you upload. How we handle your data is
          described in our{" "}
          <Link href="/privacy" className="underline">
            Privacy Policy
          </Link>
          .
        </p>
      }
      sections={sections}
    />
  );
}
