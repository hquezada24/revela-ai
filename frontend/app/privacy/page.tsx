import type { Metadata } from "next";
import Link from "next/link";
import LegalPage, { LegalSection } from "@/components/legal/LegalPage";
import {
  GENERATED_MAX_DAYS,
  LEGAL,
  RETENTION,
  SUBPROCESSORS,
  UPLOAD_MAX_HOURS,
} from "@/lib/legal";

export const metadata: Metadata = {
  title: "Privacy Policy — Révéla",
  description: "How Révéla collects, uses, stores and deletes your data and photos.",
};

const mail = (
  <a href={`mailto:${LEGAL.contactEmail}`}>{LEGAL.contactEmail}</a>
);

const sections: LegalSection[] = [
  {
    id: "who-we-are",
    title: "Who we are",
    body: (
      <p>
        {LEGAL.companyName} ({LEGAL.companyAddress}) is the controller of the
        personal data described in this policy. You can reach us about privacy
        at any time at {mail}.
      </p>
    ),
  },
  {
    id: "data-we-collect",
    title: "Data we collect",
    body: (
      <ul>
        <li>
          <strong>Account data:</strong> your email address, your password
          (stored only as a one-way hash), and optionally your age and
          preferred language.
        </li>
        <li>
          <strong>Photos you upload</strong> and the images we generate from
          them.
        </li>
        <li>
          <strong>Generation details:</strong> the style, format and optional
          instructions you choose, the status of each generation, and the
          date and time you confirmed you have the right to use the photo.
        </li>
        <li>
          <strong>Token data:</strong> your token balance and the history of
          tokens spent and refunded.
        </li>
        <li>
          <strong>Technical data:</strong> error reports and server logs
          needed to keep the service secure and working.
        </li>
      </ul>
    ),
  },
  {
    id: "photos-and-faces",
    title: "Photos of faces and biometric data",
    body: (
      <>
        <p>
          Photos of a person&apos;s face can be sensitive data. We treat every
          photo you upload as such, and we limit what we do with it:
        </p>
        <ul>
          <li>
            We use a photo only to generate the image you asked for. We do not
            use it to identify anyone, we do not create or store face
            templates or face geometry, and we do not use your photos or
            results to train AI models.
          </li>
          <li>We never sell your photos or share them for advertising.</li>
          <li>
            Before each upload you confirm that the photo is of you, or that
            you have the permission of every person in it. Please do not
            upload photos of children.
          </li>
          <li>
            Uploaded photos are deleted automatically, as described in{" "}
            <a href="#retention">How long we keep data</a>.
          </li>
        </ul>
        <p>
          Where the law treats these photos as biometric or special category
          data, we process them on the basis of your explicit consent, which
          you give by ticking the consent box before each generation. You can
          withdraw it at any time by deleting your account; this does not
          affect processing that already took place.
        </p>
      </>
    ),
  },
  {
    id: "how-we-use",
    title: "How we use your data and why",
    body: (
      <ul>
        <li>
          <strong>To provide the service</strong> (create your account, run
          generations, keep your token balance): necessary to perform our
          contract with you.
        </li>
        <li>
          <strong>To process photos of faces:</strong> your explicit consent,
          as explained above.
        </li>
        <li>
          <strong>To keep the service secure and fix errors:</strong> our
          legitimate interest in running a reliable service.
        </li>
        <li>
          <strong>To meet legal obligations</strong>, such as tax records for
          purchases.
        </li>
      </ul>
    ),
  },
  {
    id: "sharing",
    title: "Who we share data with",
    body: (
      <>
        <p>
          We share personal data only with service providers that process it
          on our behalf and under our instructions:
        </p>
        <ul>
          {SUBPROCESSORS.map((p) => (
            <li key={p.name}>
              <strong>{p.name}:</strong> {p.purpose}.
            </li>
          ))}
        </ul>
        <p>
          We may also disclose data when the law requires it, or to protect
          the rights and safety of our users or others.
        </p>
      </>
    ),
  },
  {
    id: "transfers",
    title: "International transfers",
    body: (
      <p>
        Some of our providers process data outside your country, including in
        the United States. Where required, we rely on safeguards such as the
        European Commission&apos;s Standard Contractual Clauses.
      </p>
    ),
  },
  {
    id: "retention",
    title: "How long we keep data",
    body: (
      <ul>
        <li>
          <strong>Uploaded photos</strong> are deleted as soon as your
          generation finishes, whether it succeeds or fails. As a safeguard,
          our storage automatically deletes any uploaded photo{" "}
          {RETENTION.uploadDays} day{RETENTION.uploadDays === 1 ? "" : "s"}{" "}
          after upload, so no uploaded photo is kept longer than{" "}
          {UPLOAD_MAX_HOURS} hours.
        </li>
        <li>
          <strong>Generated images</strong> are deleted automatically{" "}
          {RETENTION.generatedDays} days after they are created (at the latest
          within {GENERATED_MAX_DAYS} days). Download any image you want to
          keep.
        </li>
        <li>
          <strong>Account and token data</strong> are kept while your account
          exists.
        </li>
        <li>
          When you <strong>delete your account</strong>, we delete your
          account data at once and queue every image we hold for you for
          deletion from storage.
        </li>
        <li>
          Records we must keep by law (for example, purchase records) are kept
          only for the period the law requires.
        </li>
      </ul>
    ),
  },
  {
    id: "rights",
    title: "Your rights",
    body: (
      <>
        <p>
          Depending on where you live, you have the right to access, correct,
          delete or export your personal data, to restrict or object to its
          processing, and to withdraw your consent at any time. You can delete
          your account at any time, or write to {mail} and we will act on
          your request within 30 days.
        </p>
        <p>
          You also have the right to complain to your data protection
          authority.
        </p>
      </>
    ),
  },
  {
    id: "cookies",
    title: "Cookies",
    body: (
      <p>
        We use one strictly necessary cookie, <code>session_id</code>, to
        keep you signed in. It holds a random identifier and nothing else. It
        is set when you log in, stops working after 7 days without use and at
        most 30 days after you logged in, and is removed when you log out or
        delete your account. We do not use advertising or analytics
        cookies, so we do not ask for cookie consent. If we ever add them, we
        will update this policy and ask for your consent first.
      </p>
    ),
  },
  {
    id: "security",
    title: "Security",
    body: (
      <p>
        Data is encrypted in transit (HTTPS) and at rest in our storage
        provider. Photos are stored privately and can only be opened through
        short-lived links issued to your account. No system is perfectly
        secure, but we will notify you and the authorities of a breach where
        the law requires it.
      </p>
    ),
  },
  {
    id: "children",
    title: "Children",
    body: (
      <p>
        Révéla is only for people aged {LEGAL.minimumAge} or older. We do not
        knowingly collect data from children. If you believe a child has used
        the service or appears in an uploaded photo, contact us at {mail} and
        we will delete the data.
      </p>
    ),
  },
  {
    id: "changes",
    title: "Changes to this policy",
    body: (
      <p>
        If we change this policy, we will update the date above. If the
        change is significant, we will tell you by email or in the app before
        it takes effect.
      </p>
    ),
  },
];

export default function PrivacyPage() {
  return (
    <LegalPage
      title="Privacy Policy"
      intro={
        <p>
          This policy explains what personal data Révéla collects, how we use
          it, and how long we keep it, with special attention to the photos
          you upload. Please also read our{" "}
          <Link href="/terms" className="underline">
            Terms of Service
          </Link>
          .
        </p>
      }
      sections={sections}
    />
  );
}
