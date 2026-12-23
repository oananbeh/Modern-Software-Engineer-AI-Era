import { useEffect, useState } from "react";
import { api } from "./api";

// Load one API path. Exactly one of data and error is set once loading finishes.
export function useApi<T>(path: string, refresh = 0) {
  const [state, setState] = useState<{ data?: T; error?: string }>({});
  useEffect(() => {
    let live = true;
    api<T>(path).then((data) => live && setState({ data }),
                      (e) => live && setState({ error: String(e.message ?? e) }));
    return () => { live = false; };
  }, [path, refresh]);
  return state;
}
