import { useState } from "react";
import { Badge, DataTable, Panel, TextField, Alert, type Column } from "../components";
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
      <TextField label="Search products" value={query} onChange={setQuery} />
      {error ? <Alert>Could not load stock: {error}</Alert>
             : <DataTable caption={`${rows.length} of ${data?.length ?? 0} products`}
                          columns={columns} rows={rows} rowKey={(p) => p.sku} />}
    </Panel>
  );
}
