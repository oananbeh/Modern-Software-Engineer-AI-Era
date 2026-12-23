// Stand-in for an interface generator's output from a one-line request with no design
// system in context: "a stock table for an inventory dashboard with search and refresh".
import { useState } from "react";
import type { Product } from "../api";
import { useApi } from "../useApi";

export function StockPanel() {
  const [refresh, setRefresh] = useState(0);
  const { data } = useApi<Product[]>("/api/products", refresh);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const rows = (data ?? []).filter((p) => p.name.toLowerCase().includes(query.toLowerCase()));
  return (
    <div style={{ background: "#fff", borderRadius: "12px", padding: "20px",
                  boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "16px" }}>
        <div style={{ fontSize: "18px", fontWeight: 600 }}>Inventory</div>
        <div style={{ display: "flex", gap: "8px" }}>
          <input placeholder="Search..." value={query} onChange={(e) => setQuery(e.target.value)}
                 style={{ border: "1px solid #e5e7eb", borderRadius: "8px", padding: "6px 10px" }} />
          <button onClick={() => setRefresh((n) => n + 1)}
                  style={{ border: "none", background: "transparent", width: "20px",
                           height: "20px", padding: 0 }}>
            <svg width="16" height="16" viewBox="0 0 24 24"><path d="M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a6 6 0 1 0 2 5"
                 fill="none" stroke="currentColor" /></svg>
          </button>
        </div>
      </div>
      <div style={{ fontSize: "12px", color: "#9ca3af", marginBottom: "8px" }}>
        Showing {rows.length} items
      </div>
      {rows.map((p) => (
        <div key={p.sku} onClick={() => setOpen(open === p.sku ? null : p.sku)}
             style={{ display: "grid", gridTemplateColumns: "1fr 2fr 1fr 1fr", padding: "10px 0",
                      borderBottom: "1px solid #f3f4f6", cursor: "pointer" }}>
          <span style={{ color: "#6b7280" }}>{p.sku}</span>
          <span>{p.name}</span>
          <span>${(p.price_cents / 100).toFixed(2)}</span>
          <span style={{ color: p.low ? "#ef4444" : "#10b981", fontWeight: 600 }}>{p.available}</span>
          {open === p.sku && <span style={{ gridColumn: "1 / -1", color: "#9ca3af", fontSize: "12px" }}>
            Reorder point: {p.reorder_point}</span>}
        </div>
      ))}
    </div>
  );
}
