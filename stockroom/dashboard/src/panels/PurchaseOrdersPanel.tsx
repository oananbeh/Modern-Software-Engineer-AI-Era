import { useState } from "react";
import { Alert, Button, DataTable, Panel, type Column } from "../components";
import { api, type Me, type PurchaseOrder } from "../api";
import { formatCents } from "../money";
import { useApi } from "../useApi";

// specs/po-approval.md. The Approve button is a convenience; the server decides (AC-P2).
export function PurchaseOrdersPanel({ me }: { me: Me }) {
  const [refresh, setRefresh] = useState(0);
  const [failure, setFailure] = useState("");
  const { data, error } = useApi<PurchaseOrder[]>("/api/purchase-orders", refresh);
  const approve = (id: number) => api(`/api/purchase-orders/${id}/approve`, "POST")
    .then(() => setRefresh((n) => n + 1), (e) => setFailure(String(e.message)));
  const columns: Column<PurchaseOrder>[] = [
    { header: "PO", cell: (p) => `#${p.id}` },
    { header: "SKU", cell: (p) => p.sku },
    { header: "Qty", cell: (p) => p.qty, numeric: true },
    { header: "Total", cell: (p) => formatCents(p.total_cents), numeric: true },
    { header: "Status", cell: (p) => p.status === "approved" ? `approved by ${p.approved_by}` : p.status },
    { header: "Action", cell: (p) => p.status === "open" && me.role === "manager"
        ? <Button onClick={() => approve(p.id)}>Approve PO #{p.id}</Button> : "" },
  ];
  return (
    <Panel title="Purchase orders">
      {failure && <Alert>Approval failed: {failure}</Alert>}
      {error ? <Alert>Could not load purchase orders: {error}</Alert>
             : <DataTable caption="Opened by the nightly reorder job" columns={columns}
                          rows={data ?? []} rowKey={(p) => p.id} />}
    </Panel>
  );
}
