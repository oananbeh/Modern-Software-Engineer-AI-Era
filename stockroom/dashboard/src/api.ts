// The dashboard's only route to the server. The token comes from the sign-in form at run time.
export type Product = { sku: string; name: string; price_cents: number; available: number;
                        reorder_point: number; low: boolean };
export type Order = { id: number; customer: string; status: string; created_at: string;
                      total_cents: number; lines: number };
export type PurchaseOrder = { id: number; sku: string; qty: number; unit_cost_cents: number;
                              total_cents: number; status: "open" | "approved" | "cancelled";
                              approved_by: string | null };
export type Me = { name: string; role: "staff" | "manager" };

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

let token = "";
export const setToken = (t: string) => { token = t; };

export async function api<T>(path: string, method = "GET"): Promise<T> {
  const res = await fetch(path, { method, headers: { Authorization: `Bearer ${token}` } });
  const body = await res.json();
  if (!res.ok) throw new ApiError(res.status, body.error ?? res.statusText);
  return body as T;
}
