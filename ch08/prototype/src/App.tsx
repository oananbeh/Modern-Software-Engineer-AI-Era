// Prototype built in an afternoon with a hosted app generator (stand-in, written for this
// chapter). It answered three questions for the shop owner; see Section 8.2.3.
import { useEffect, useState } from "react";

const API = "http://localhost:8000";
const TOKEN = "tok-manager-1"; // TODO: login

type Item = { sku: string; name: string; price: number; stock: number; min: number };
type PO = { id: number; sku: string; qty: number; cost: number; approved: boolean };

const MOCK_ITEMS: Item[] = [
  { sku: "MUG-01", name: "Stoneware mug", price: 12.0, stock: 42, min: 10 },
  { sku: "TEE-02", name: "Logo tee", price: 18.0, stock: 3, min: 8 },
  { sku: "BAG-04", name: "Canvas bag", price: 25.0, stock: 2, min: 5 },
  { sku: "PEN-06", name: "Gel pen, black", price: 2.5, stock: 0, min: 25 },
];
const MOCK_POS: PO[] = [
  { id: 1, sku: "PEN-06", qty: 100, cost: 0.95, approved: false },
  { id: 2, sku: "TEE-02", qty: 40, cost: 7.1, approved: false },
];

export default function App() {
  const [items, setItems] = useState<Item[]>(MOCK_ITEMS);
  const [pos, setPos] = useState<PO[]>(MOCK_POS);
  const [q, setQ] = useState("");
  const [tab, setTab] = useState<"stock" | "pos" | "value">("stock");

  useEffect(() => {
    const load = () =>
      fetch(`${API}/api/products`, { headers: { Authorization: `Bearer ${TOKEN}` } })
        .then((r) => r.json())
        .then((rows) => setItems(rows.map((r: any) => ({ sku: r.sku, name: r.name,
          price: r.price_cents / 100, stock: r.available, min: r.reorder_point }))))
        .catch(() => setItems(MOCK_ITEMS));
    load();
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, []);

  const approve = (id: number) => setPos(pos.map((p) => (p.id === id ? { ...p, approved: true } : p)));
  const shown = items.filter((i) => i.name.toLowerCase().includes(q.toLowerCase()));
  const stockValue = items.reduce((sum, i) => sum + i.price * i.stock, 0);
  const poTotal = (p: PO) => p.cost * p.qty;

  return (
    <div style={{ fontFamily: "Inter", padding: 24, background: "#f8fafc", minHeight: "100vh" }}>
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        {(["stock", "pos", "value"] as const).map((t) => (
          <div key={t} onClick={() => setTab(t)}
               style={{ padding: "6px 12px", borderRadius: 999, cursor: "pointer",
                        background: tab === t ? "#6366f1" : "#e2e8f0", color: tab === t ? "#fff" : "#334155" }}>
            {t === "stock" ? "Stock" : t === "pos" ? "Purchase orders" : "Stock value"}
          </div>
        ))}
      </div>
      {tab === "stock" && (
        <div>
          <input placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)}
                 style={{ padding: 8, border: "1px solid #cbd5e1", borderRadius: 8, marginBottom: 12 }} />
          {shown.map((i) => (
            <div key={i.sku} style={{ display: "flex", justifyContent: "space-between", padding: 10,
                                      background: "#fff", marginBottom: 6, borderRadius: 8 }}>
              <span>{i.name}</span>
              <span>${i.price.toFixed(2)}</span>
              <span style={{ color: i.stock < i.min ? "#ef4444" : "#22c55e" }}>{i.stock}</span>
            </div>
          ))}
        </div>
      )}
      {tab === "pos" && (
        <div>
          {pos.map((p) => (
            <div key={p.id} style={{ display: "flex", gap: 16, padding: 10, background: "#fff",
                                     marginBottom: 6, borderRadius: 8 }}>
              <span>PO #{p.id}</span><span>{p.sku}</span><span>{p.qty}</span>
              <span>${poTotal(p).toFixed(2)}</span>
              {p.approved ? <span style={{ color: "#22c55e" }}>Approved</span>
                          : <button onClick={() => approve(p.id)}>Approve</button>}
            </div>
          ))}
        </div>
      )}
      {tab === "value" && (
        <div style={{ fontSize: 32, fontWeight: 700 }}>${stockValue.toFixed(2)}</div>
      )}
    </div>
  );
}
