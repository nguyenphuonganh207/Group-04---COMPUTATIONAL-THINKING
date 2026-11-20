const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

/** The API sends money as integer cents. */
export const formatCents = (cents) => usd.format(cents / 100);
