"use client";

import Link from "next/link";
import { Check } from "lucide-react";
import C from "@/styles/colors";
import { FONT_UI } from "@/styles/fonts";
import { UPLOAD_MAX_HOURS } from "@/lib/legal";

interface ImageRightsConsentProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

// Required before every generation; the backend rejects jobs without it
// (JobCreate.image_rights_confirmed) and stores when it was given.
export default function ImageRightsConsent({
  checked,
  onChange,
  disabled = false,
}: ImageRightsConsentProps) {
  return (
    <label
      className={`flex items-start gap-3 rounded-2xl p-3.5 transition-colors ${
        disabled ? "opacity-60 cursor-not-allowed" : "cursor-pointer"
      }`}
      style={{
        fontFamily: FONT_UI,
        background: C.glass,
        border: `1px solid ${checked ? "rgba(236,72,153,0.4)" : C.border}`,
      }}
    >
      <input
        type="checkbox"
        className="peer sr-only"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
      />
      <span
        aria-hidden
        className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md transition-all peer-focus-visible:ring-2 peer-focus-visible:ring-pink-500"
        style={{
          background: checked ? C.grad : "rgba(255,255,255,0.04)",
          border: checked ? "none" : `1px solid rgba(255,255,255,0.24)`,
        }}
      >
        {checked && <Check size={13} className="text-white" strokeWidth={3} />}
      </span>
      <span className="text-xs leading-relaxed" style={{ color: C.muted }}>
        <span className="font-semibold" style={{ color: C.text }}>
          I have the right to use this photo.
        </span>{" "}
        It shows me, or I have the permission of everyone in it, and no one in
        it is a minor. I accept the{" "}
        <Link
          href="/terms#your-photos"
          target="_blank"
          className="underline"
          style={{ color: C.pink }}
        >
          Terms
        </Link>{" "}
        and the{" "}
        <Link
          href="/privacy#photos-and-faces"
          target="_blank"
          className="underline"
          style={{ color: C.pink }}
        >
          Privacy Policy
        </Link>
        . The photo is deleted after generation (at most {UPLOAD_MAX_HOURS}h).
      </span>
    </label>
  );
}
