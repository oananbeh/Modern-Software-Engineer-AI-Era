// StockRoom's component inventory. Panels compose these; they do not style raw elements.
import type { ReactNode } from "react";

const v = (name: string) => `var(--${name})`;

export function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-labelledby={`h-${title}`} style={{ background: v("color-surface"),
      border: `${v("border-width")} solid ${v("color-border")}`, borderRadius: v("radius-1"), padding: v("space-4") }}>
      <h2 id={`h-${title}`} style={{ margin: `0 0 ${v("space-3")}`, fontSize: v("font-size-body") }}>{title}</h2>
      {children}
    </section>
  );
}

export function Button({ children, onClick, disabled }:
    { children: ReactNode; onClick: () => void; disabled?: boolean }) {
  return (
    <button type="button" onClick={onClick} disabled={disabled} style={{
      minHeight: v("target-min"), padding: `0 ${v("space-3")}`, border: "none",
      borderRadius: v("radius-1"), background: v("color-accent"), color: v("color-on-accent"),
      font: "inherit", cursor: "pointer" }}>{children}</button>
  );
}

export function TextField({ label, value, onChange, type = "text" }:
    { label: string; value: string; onChange: (s: string) => void; type?: string }) {
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: v("space-1"),
      fontSize: v("font-size-small"), color: v("color-text-muted") }}>
      {label}
      <input type={type} value={value} onChange={(e) => onChange(e.target.value)} style={{
        minHeight: v("target-min"), padding: `0 ${v("space-2")}`, font: "inherit",
        border: `${v("border-width")} solid ${v("color-border")}`, borderRadius: v("radius-1"), color: v("color-text") }} />
    </label>
  );
}

export function Checkbox({ label, checked, onChange }:
    { label: string; checked: boolean; onChange: (b: boolean) => void }) {
  return (
    <label style={{ display: "inline-flex", alignItems: "center", gap: v("space-2"),
      minHeight: v("target-min") }}>
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)}
             style={{ width: v("target-min"), height: v("target-min"), margin: 0 }} />
      {label}
    </label>
  );
}

export function Badge({ children }: { children: ReactNode }) {
  return (
    <span style={{ background: v("color-warning-bg"), color: v("color-warning-text"),
      padding: `0 ${v("space-2")}`, borderRadius: v("radius-1"), fontSize: v("font-size-small"),
      fontWeight: 600 }}>{children}</span>
  );
}

export type Column<T> = { header: string; cell: (row: T) => ReactNode; numeric?: boolean };

export function DataTable<T>({ caption, columns, rows, rowKey }:
    { caption: string; columns: Column<T>[]; rows: T[]; rowKey: (r: T) => string | number }) {
  const cell = (numeric?: boolean) => ({ padding: `${v("space-2")} ${v("space-3")}`,
    textAlign: (numeric ? "right" : "left") as "right" | "left",
    borderBottom: `${v("border-width")} solid ${v("color-border")}` });
  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <caption style={{ textAlign: "left", color: v("color-text-muted"),
        fontSize: v("font-size-small"), paddingBottom: v("space-2") }}>{caption}</caption>
      <thead><tr>{columns.map((c) => <th key={c.header} scope="col" style={cell(c.numeric)}>{c.header}</th>)}</tr></thead>
      <tbody>{rows.map((r) => <tr key={rowKey(r)}>
        {columns.map((c) => <td key={c.header} style={cell(c.numeric)}>{c.cell(r)}</td>)}</tr>)}</tbody>
    </table>
  );
}

export function Alert({ children }: { children: ReactNode }) {
  return <p role="alert" style={{ color: v("color-danger-text"), margin: 0 }}>{children}</p>;
}
