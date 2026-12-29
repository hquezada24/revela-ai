// lib/legal.ts
// Facts the Privacy Policy, Terms and consent UI quote. Keep them true:
// they are promises to users.

// TODO(legal): replace every placeholder below before launch.
export const LEGAL = {
  companyName: "Révéla AI, Inc.", // exact registered legal name
  companyAddress: "[Registered address]",
  contactEmail: "privacy@[your-domain]",
  governingLaw: "[country / state]", // e.g. "Spain", "the State of Delaware"
  lastUpdated: "December 27, 2026",
  minimumAge: 18, // matches the backend (UserBase.age ge=18)
};

// Must match backend/app/core/retention.py. After changing them, re-run
// backend/scripts/configure_r2_lifecycle.py --apply.
export const RETENTION = {
  uploadDays: 1,
  generatedDays: 30,
};

// R2 removes expired objects up to ~24h after the rule's deadline, so the
// policy promises the outer bound.
export const UPLOAD_MAX_HOURS = (RETENTION.uploadDays + 1) * 24;
export const GENERATED_MAX_DAYS = RETENTION.generatedDays + 1;

// Service providers that receive personal data (keep in sync with the code)
export const SUBPROCESSORS = [
  {
    name: "Cloudflare (R2)",
    purpose: "Stores uploaded photos and generated images",
  },
  {
    name: "xAI",
    purpose: "Generates the edited image from your photo and settings",
  },
  {
    name: "Sentry",
    purpose: "Error monitoring (technical logs, which may include your user ID)",
  },
  // TODO(legal): add the database/API hosting provider and the payment
  // processor once they are chosen.
];
