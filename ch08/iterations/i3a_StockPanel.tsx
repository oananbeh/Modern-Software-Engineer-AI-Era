// Iteration 3 as returned for "add a 'low stock only' toggle next to the search box".
// The generator rewrote the whole file.
import { useState } from "react";
import { Button, DataTable, Panel, type Column } from "../components";
import type { Product } from "../api";
import { useApi } from "../useApi";

export function StockPanel() {
  const { data } = useApi<Product[]>("/api/products");
  const [query, setQuery] = useState("");
  const [lowOnly, setLowOnly] = useState(false);
  const rows = (data ?? [])
    .filter((p) => p.name.toLowerCase().includes(query.toLowerCase()))
    .filter((p) => !lowOnly || p.low);
  const columns: Column<Product>[] = [
    { header: "SKU", cell: (p) => p.sku },
    { header: "Product", cell: (p) => p.name },
    { header: "Price", cell: (p) => `$${(p.price_cents / 100).toFixed(2)}`, numeric: true },
    { header: "Available", cell: (p) => (
      <span style={{ color: p.low ? "#dc2626" : "inherit" }}>{p.available}</span>), numeric: true },
  ];
  return (
    <Panel title="Stock">
      <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
        <input placeholder="Search products" value={query} onChange={(e) => setQuery(e.target.value)} />
        <input type="checkbox" checked={lowOnly} onChange={(e) => setLowOnly(e.target.checked)} />
        <span>Low stock only</span>
        <Button onClick={() => setQuery("")}>Clear</Button>
      </div>
      <DataTable caption={`${rows.length} of ${data?.length ?? 0} products`}
                 columns={columns} rows={rows} rowKey={(p) => p.sku} />
    </Panel>
  );
}
