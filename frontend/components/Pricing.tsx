"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import Section from "./Section";
import SectionTitle from "./SectionTitle";
import SectionLabel from "./SectionLabel";
import GradText from "./GradText";
import { FONT_UI, FONT_DISPLAY } from "@/styles/fonts";
import C from "@/styles/colors";
import { Check } from "lucide-react";
import useAuth from "@/hooks/useAuth";
import { SUBSCRIPTIONS_ENABLED } from "@/lib/launch";
import {
  SIGNUP_FREE_TOKENS,
  SUBSCRIPTION_PLANS,
  TOKEN_PACKS,
  TOKENS_PER_IMAGE,
  formatPrice,
  pricePerTokenCents,
  yearlySavingsPercent,
  yearlyTotalCents,
  type TokenPack,
} from "@/lib/pricing";

type BillingPeriod = "monthly" | "yearly";

// ─── Shared card ──────────────────────────────────────────────────────────────

interface PriceCardProps {
  name: string;
  price: string;
  period?: string;
  note?: string;
  desc: string;
  features: string[];
  cta: ReactNode;
  badge?: string;
  highlight?: boolean;
}

function PriceCard({
  name,
  price,
  period,
  note,
  desc,
  features,
  cta,
  badge,
  highlight = false,
}: PriceCardProps) {
  return (
    <div
      className="relative rounded-3xl p-8 flex flex-col transition-all duration-300"
      style={{
        background: highlight ? "rgba(109,40,217,0.12)" : C.glass,
        border: highlight
          ? "1px solid rgba(109,40,217,0.4)"
          : `1px solid ${C.border}`,
        boxShadow: highlight
          ? "0 0 0 1px rgba(109,40,217,0.1), 0 24px 64px rgba(109,40,217,0.25)"
          : "none",
      }}
    >
      {badge && (
        <div
          className="absolute -top-3.5 left-1/2 -translate-x-1/2 rounded-full px-4 py-1 text-xs font-bold text-white"
          style={{ background: C.grad, fontFamily: FONT_UI, whiteSpace: "nowrap" }}
        >
          {badge}
        </div>
      )}

      <div className="mb-6">
        <p
          className="text-sm font-semibold mb-1"
          style={{ fontFamily: FONT_UI, color: highlight ? C.pink : C.muted }}
        >
          {name}
        </p>
        <div className="flex items-end gap-1.5 mb-1">
          <span
            className="text-4xl font-bold"
            style={{ fontFamily: FONT_DISPLAY, fontStyle: "italic", color: C.text }}
          >
            {price}
          </span>
          {period && (
            <span
              className="text-sm mb-1.5"
              style={{ fontFamily: FONT_UI, color: C.muted }}
            >
              {period}
            </span>
          )}
        </div>
        <div style={{ height: 16 }}>
          {note && (
            <p
              className="text-[11px] font-medium"
              style={{ fontFamily: FONT_UI, color: highlight ? C.pink : C.muted }}
            >
              {note}
            </p>
          )}
        </div>
        <p
          className="text-sm mt-4"
          style={{ fontFamily: FONT_UI, color: C.muted, lineHeight: 1.5 }}
        >
          {desc}
        </p>
      </div>

      <ul className="space-y-3 flex-1 mb-8">
        {features.map((f) => (
          <li key={f} className="flex items-start gap-2.5">
            <div
              className="flex h-4.5 w-4.5 mt-0.5 shrink-0 items-center justify-center rounded-full"
              style={{
                background: highlight ? C.gradSubtle : "rgba(255,255,255,0.06)",
                border: `1px solid ${highlight ? "rgba(109,40,217,0.3)" : C.border}`,
              }}
            >
              <Check size={10} style={{ color: highlight ? C.pink : C.muted }} />
            </div>
            <span
              className="text-sm leading-normal"
              style={{ fontFamily: FONT_UI, color: C.muted }}
            >
              {f}
            </span>
          </li>
        ))}
      </ul>

      {cta}
    </div>
  );
}

function ctaStyle(highlight: boolean, disabled = false) {
  return {
    fontFamily: FONT_UI,
    background: highlight ? C.grad : "rgba(255,255,255,0.07)",
    color: highlight ? "white" : C.text,
    border: highlight ? "none" : `1px solid ${C.border}`,
    boxShadow: highlight ? "0 4px 16px rgba(109,40,217,0.4)" : "none",
    cursor: disabled ? "not-allowed" : "pointer",
    opacity: disabled ? 0.6 : 1,
    textDecoration: "none",
  } as const;
}

const CTA_CLASS =
  "block w-full rounded-xl py-3 text-sm font-bold text-center transition-all duration-200";

// ─── Token packs ──────────────────────────────────────────────────────────────

function packFeatures(pack: TokenPack): string[] {
  const perToken = (pricePerTokenCents(pack) / 100).toFixed(2);
  return [
    `Up to ${Math.floor(pack.tokens / TOKENS_PER_IMAGE.standard)} standard portraits`,
    `or up to ${Math.floor(pack.tokens / TOKENS_PER_IMAGE.hd)} HD portraits`,
    "All portrait styles",
    `$${perToken} per token`,
  ];
}

function PackCta({ pack, loggedIn }: { pack: TokenPack; loggedIn: boolean }) {
  const highlight = !!pack.highlight;
  if (!loggedIn) {
    return (
      <Link href="/signup" className={CTA_CLASS} style={ctaStyle(highlight)}>
        Get {pack.tokens} tokens
      </Link>
    );
  }
  // TODO: start checkout for pack.id once payments exist
  return (
    <button
      type="button"
      disabled
      className={CTA_CLASS}
      style={ctaStyle(highlight, true)}
    >
      Checkout coming soon
    </button>
  );
}

// ─── Subscriptions (hidden while SUBSCRIPTIONS_ENABLED is false) ──────────────

function Subscriptions() {
  const [billingPeriod, setBillingPeriod] = useState<BillingPeriod>("monthly");
  const maxSavings = Math.max(...SUBSCRIPTION_PLANS.map(yearlySavingsPercent));

  return (
    <div className="mt-24">
      <div className="text-center mb-10">
        <SectionTitle center>
          Or <GradText>Subscribe</GradText>
        </SectionTitle>
      </div>

      <div className="flex justify-center mb-16">
        <div
          className="inline-flex rounded-full p-1 border"
          style={{ background: "rgba(255,255,255,0.03)", borderColor: C.border }}
        >
          {(["monthly", "yearly"] as const).map((p) => {
            const active = billingPeriod === p;
            return (
              <button
                key={p}
                onClick={() => setBillingPeriod(p)}
                className="rounded-full px-5 py-2 text-xs font-semibold transition-all duration-200 flex items-center gap-1.5"
                style={{
                  background: active ? C.grad : "transparent",
                  color: active ? "white" : C.muted,
                  fontFamily: FONT_UI,
                  border: "none",
                  cursor: "pointer",
                }}
              >
                <span>{p === "monthly" ? "Monthly" : "Yearly"}</span>
                {p === "yearly" && (
                  <span
                    className="rounded-full px-2 py-0.5 text-[9px] font-bold"
                    style={{
                      background: active
                        ? "rgba(255,255,255,0.2)"
                        : "rgba(236,72,153,0.15)",
                      color: active ? "white" : C.pink,
                      fontFamily: FONT_UI,
                    }}
                  >
                    Save up to {maxSavings}%
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-8 max-w-3xl mx-auto px-4 md:px-0">
        {SUBSCRIPTION_PLANS.map((plan) => {
          const yearly = billingPeriod === "yearly";
          return (
            <PriceCard
              key={plan.name}
              name={plan.name}
              price={formatPrice(yearly ? plan.yearlyMonthlyCents : plan.monthlyCents)}
              period="/month"
              note={
                yearly
                  ? `Billed annually (${formatPrice(yearlyTotalCents(plan))}/yr)`
                  : undefined
              }
              desc={plan.desc}
              features={[
                `${plan.monthlyTokens} tokens every month`,
                ...plan.features,
              ]}
              badge={plan.badge}
              highlight={plan.highlight}
              cta={
                <Link
                  href="/signup"
                  className={CTA_CLASS}
                  style={ctaStyle(!!plan.highlight)}
                >
                  {plan.cta}
                </Link>
              }
            />
          );
        })}
      </div>
    </div>
  );
}

// ─── Page section ─────────────────────────────────────────────────────────────

function Pricing() {
  const { user } = useAuth();

  return (
    <div id="pricing" style={{ background: C.bg, borderTop: `1px solid ${C.border}` }}>
      <Section className="py-24">
        <div className="text-center mb-16">
          <SectionLabel>Pricing</SectionLabel>
          <SectionTitle center>
            Buy <GradText>Tokens</GradText>
          </SectionTitle>
          <p
            className="max-w-md mx-auto mt-4"
            style={{ fontFamily: FONT_UI, color: C.muted, lineHeight: 1.7 }}
          >
            Pay once, no subscription. A standard portrait costs{" "}
            {TOKENS_PER_IMAGE.standard} token and an HD portrait costs{" "}
            {TOKENS_PER_IMAGE.hd}. New accounts start with{" "}
            {SIGNUP_FREE_TOKENS} free tokens.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto px-4 md:px-0">
          {TOKEN_PACKS.map((pack) => (
            <PriceCard
              key={pack.id}
              name={pack.name}
              price={formatPrice(pack.priceCents)}
              note={`${pack.tokens} tokens · one-time payment`}
              desc={`${pack.tokens} tokens to spend on portraits.`}
              features={packFeatures(pack)}
              badge={pack.highlight ? "Best value for most" : undefined}
              highlight={pack.highlight}
              cta={<PackCta pack={pack} loggedIn={!!user} />}
            />
          ))}
        </div>

        {SUBSCRIPTIONS_ENABLED && <Subscriptions />}
      </Section>
    </div>
  );
}

export default Pricing;
