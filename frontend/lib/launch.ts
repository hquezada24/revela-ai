// What is live for users. Everything else stays in the code but is hidden:
// its links are removed and next.config.ts redirects its URLs away.
// To launch a service, add its slug here. Keep this file free of imports so
// next.config.ts can load it.

export const ALL_SERVICE_SLUGS = [
  "portraits",
  "hair-studio",
  "virtual-try-on",
  "makeup-studio",
  "ai-stylist",
  "color-analysis",
] as const;

export type ServiceSlug = (typeof ALL_SERVICE_SLUGS)[number];

export const LAUNCHED_SERVICES: readonly ServiceSlug[] = ["portraits"];

export function isServiceLaunched(slug: ServiceSlug): boolean {
  return LAUNCHED_SERVICES.includes(slug);
}

export const HIDDEN_SERVICES = ALL_SERVICE_SLUGS.filter(
  (slug) => !isServiceLaunched(slug),
);

// Monthly and yearly plans. Off until subscriptions are built; only one-time
// token packs are sold.
export const SUBSCRIPTIONS_ENABLED = false;
