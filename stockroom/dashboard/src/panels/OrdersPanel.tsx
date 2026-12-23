import { Alert, DataTable, Panel, type Column } from "../components";
import type { Order } from "../api";
import { formatCents } from "../money";
import { useApi } from "../useApi";

const columns: Column<Order>[] = [
  { header: "Order", cell: (o) => `#${o.id}` },
  { header: "Customer", cell: (o) => o.customer },
  { header: "Status", cell: (o) => o.status },
  { header: "Placed", cell: (o) => o.created_at.slice(0, 10) },
  { header: "Total", cell: (o) => formatCents(o.total_cents), numeric: true },
];

export function OrdersPanel() {
  const { data, error } = useApi<Order[]>("/api/orders/recent");
  return (
    <Panel title="Recent orders">
      {error ? <Alert>Could not load orders: {error}</Alert>
             : <DataTable caption="Ten most recent" columns={columns} rows={data ?? []}
                          rowKey={(o) => o.id} />}
    </Panel>
  );
}
