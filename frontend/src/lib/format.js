const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

/** Format integer cents as USD currency string. */
export const formatCents = (cents) =>
  cents === null || cents === undefined || Number.isNaN(Number(cents))
    ? "—"
    : usd.format(Number(cents) / 100);

/** Format integer cents/sen as Malaysian Ringgit (RM) matching SROIE receipts. */
export const formatRM = (cents) =>
  cents === null || cents === undefined || Number.isNaN(Number(cents))
    ? "—"
    : `RM ${(Number(cents) / 100).toFixed(2)}`;
