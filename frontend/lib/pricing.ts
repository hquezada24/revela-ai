// Prices shown on the pricing page. Amounts are in cents, and every derived
// figure (yearly totals, savings, price per token) is computed from them, so
// the page cannot show numbers that disagree with each other.
//
// These are display prices only. When checkout is built, the server must
// decide what is charged and how many tokens are granted, never the browser.

// Portrait cost in tokens, as charged by the backend (TOKENS_PER_IMAGE in
// backend/app/services/token_service.py). Keep the two in step.
export const TOKENS_PER_IMAGE = { standard: 1, hd: 2 } as const;

// Tokens every new account starts with (SIGNUP_FREE_TOKENS in
// backend/app/services/token_service.py). Keep the two in step.
export const SIGNUP_FREE_TOKENS = 3;

// ─── One-time token packs (what we sell at launch) ───────────────────────────

export interface TokenPack {
  id: string;
  name: string;
  tokens: number;
  priceCents: number;
  highlight?: boolean;
}

// Per token these cost more than the subscriptions below, so a subscription
// stays the better deal for people who generate every month.
export const TOKEN_PACKS: TokenPack[] = [
  { id: "starter", name: "Starter", tokens: 20, priceCents: 499 },
  {
    id: "popular",
    name: "Popular",
    tokens: 60,
    priceCents: 1299,
    highlight: true,
  },
  { id: "studio", name: "Studio", tokens: 150, priceCents: 2799 },
];

// ─── Subscriptions (hidden: SUBSCRIPTIONS_ENABLED in lib/launch.ts) ──────────

export interface SubscriptionPlan {
  name: string;
  // Tokens granted each month, monthly or yearly billing alike
  monthlyTokens: number;
  monthlyCents: number;
  // Monthly equivalent when billed yearly; the yearly charge is 12 times this
  yearlyMonthlyCents: number;
  desc: string;
  features: string[];
  cta: string;
  badge?: string;
  highlight?: boolean;
}

// Must match the plan table in the backend (migration c5d1e7a2b9f4). Only
// features that exist today.
export const SUBSCRIPTION_PLANS: SubscriptionPlan[] = [
  {
    name: "Pro",
    monthlyTokens: 70,
    monthlyCents: 1099,
    yearlyMonthlyCents: 899,
    desc: "For regular portrait sessions.",
    features: [
      "Standard and HD portraits",
      "All portrait styles",
    ],
    cta: "Get Pro",
  },
  {
    name: "Premium",
    monthlyTokens: 200,
    monthlyCents: 2499,
    yearlyMonthlyCents: 1999,
    desc: "For people who generate often.",
    features: [
      "Standard and HD portraits",
      "All portrait styles",
    ],
    cta: "Get Premium",
    badge: "Most Popular",
    highlight: true,
  },
];

// ─── Helpers ──────────────────────────────────────────────────────────────────

export function formatPrice(cents: number): string {
  return `$${(cents / 100).toFixed(2)}`;
}

export function yearlyTotalCents(plan: SubscriptionPlan): number {
  return plan.yearlyMonthlyCents * 12;
}

// Whole percent saved by paying yearly instead of monthly, rounded down so we
// never promise more than the real saving.
export function yearlySavingsPercent(plan: SubscriptionPlan): number {
  return Math.floor((1 - plan.yearlyMonthlyCents / plan.monthlyCents) * 100);
}

export function pricePerTokenCents(pack: TokenPack): number {
  return pack.priceCents / pack.tokens;
}
