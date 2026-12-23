// Money arrives from the API as integer cents and is formatted once, here.
const fmt = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
export const formatCents = (cents: number): string => fmt.format(cents / 100);
