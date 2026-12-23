import { useState } from "react";
import { Alert, Button, Panel, TextField } from "./components";
import { api, setToken, type Me } from "./api";
import { StockPanel } from "./panels/StockPanel";
import { OrdersPanel } from "./panels/OrdersPanel";
import { PurchaseOrdersPanel } from "./panels/PurchaseOrdersPanel";

function SignIn({ onSignIn }: { onSignIn: (me: Me) => void }) {
  const [value, setValue] = useState("");
  const [error, setError] = useState("");
  const submit = () => {
    setToken(value);
    api<Me>("/api/me").then(onSignIn, () => setError("That access token was not accepted."));
  };
  return (
    <Panel title="Sign in">
      <TextField label="Access token" type="password" value={value} onChange={setValue} />
      <p><Button onClick={submit}>Sign in</Button></p>
      {error && <Alert>{error}</Alert>}
    </Panel>
  );
}

export function App() {
  const [me, setMe] = useState<Me | null>(null);
  return (
    <main style={{ maxWidth: "var(--layout-max)", margin: "0 auto", padding: "var(--space-6)",
                   display: "grid", gap: "var(--space-4)" }}>
      <h1 style={{ margin: 0 }}>StockRoom</h1>
      {me === null ? <SignIn onSignIn={setMe} /> : <>
        <p style={{ margin: 0, color: "var(--color-text-muted)" }}>Signed in as {me.name} ({me.role})</p>
        <StockPanel />
        <OrdersPanel />
        <PurchaseOrdersPanel me={me} />
      </>}
    </main>
  );
}
