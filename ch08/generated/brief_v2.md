<stack>
React 19 + TypeScript, bundled with esbuild. No CSS framework, no new packages.
Write one file: dashboard/src/panels/StockPanel.tsx.
</stack>
<design_system>
Tokens (CSS custom properties from dashboard/tokens.json), use only these:
--color-text --color-text-muted --color-surface --color-surface-alt --color-border
--color-accent --color-on-accent --color-warning-bg --color-warning-text --color-danger-text
--space-1 --space-2 --space-3 --space-4 --space-6 --radius-1 --border-width
--font-size-body --font-size-small --target-min --layout-max
Components (import from "../components"), never raw <button>, <input>, <table>:
Panel{title} Button{onClick} TextField{label,value,onChange} Checkbox{label,checked,onChange}
Badge DataTable{caption,columns,rows,rowKey} Alert
Helpers: useApi<T>(path) from "../useApi"; formatCents(cents) from "../money".
</design_system>
<spec>
[specs/dashboard.md, criteria AC-D1, AC-D2, AC-D3, AC-D5]
</spec>
<task>
The Stock panel: product table with search, low-stock status as text, error state.
</task>
