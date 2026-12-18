import { APP_CURRENCY, APP_LOCALE } from "@/shared/config/locale";

const moneyFormatter = new Intl.NumberFormat(APP_LOCALE, {
  style: "currency",
  currency: APP_CURRENCY,
});

/** An amount kept in cents (as the API sends it), written as money: 1250 → "$12.50". */
export function formatCents(amountInCents: number): string {
  return moneyFormatter.format(amountInCents / 100);
}
