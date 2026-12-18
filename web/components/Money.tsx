"use client";

import { usd } from "@/lib/format";
import { useStore } from "@/lib/store";

/** A price in US dollars, shown in the visitor's currency (for server components; client ones call useMoney). */
export function Money({ v }: { v: number | null | undefined }) {
  useStore(); // re-render when the currency changes
  return <>{usd(v)}</>;
}

/** The price formatter for client components; calling it subscribes the component to currency changes. */
export function useMoney() {
  const { currency } = useStore();
  return (n: number | null | undefined) => usd(n, currency);
}
