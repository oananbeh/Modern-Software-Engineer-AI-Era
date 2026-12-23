// Stand-in for the same generator's output with tokens.json, the component inventory,
// and specs/dashboard.md in its context. Two lines still break the design system.
import { useState } from "react";
import { Alert, Badge, DataTable, Panel, TextField, type Column } from "../components";
import type { Product } from "../api";
import { formatCents } from "../money";
import { useApi } from "../useApi";

const columns: Column<Product>[] = [
  { header: "SKU", cell: (p) => p.sku },
  { header: "Product", cell: (p) => p.name },
  { header: "Price", cell: (p) => formatCents(p.price_cents), numeric: true },
  { header: "Available", cell: (p) => p.available, numeric: true },
  { header: "Status", cell: (p) => (p.low ? <Badge>Low</Badge> : "OK") },
];

export function StockPanel() {
  const { data, error } = useApi<Product[]>("/api/products");
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();
  const rows = (data ?? []).filter((p) => !q || p.sku.toLowerCase().includes(q)
                                         || p.name.toLowerCase().includes(q));
  return (
    <Panel title="Stock">
      <div style={{ display: "flex", gap: "12px", color: "var(--color-primary)" }}>
        <TextField label="Search products" value={query} onChange={setQuery} />
      </div>
      {error ? <Alert>Could not load stock: {error}</Alert>
             : <DataTable caption={`${rows.length} of ${data?.length ?? 0} products`}
                          columns={columns} rows={rows} rowKey={(p) => p.sku} />}
    </Panel>
  );
}
