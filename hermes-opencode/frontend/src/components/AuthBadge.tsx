import { useEffect, useState } from "react";
import { api, AuthStatus } from "../api/client";

export default function AuthBadge() {
  const [status, setStatus] = useState<AuthStatus | null>(null);

  useEffect(() => {
    const load = () => api.authStatus().then(setStatus).catch(() => setStatus(null));
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  if (!status) {
    return <span className="text-xs text-slate-500">checking…</span>;
  }

  const connected = status.mode === "real" && status.authenticated;
  const color = connected
    ? "bg-emerald-500/20 text-emerald-300 border-emerald-600"
    : "bg-amber-500/20 text-amber-300 border-amber-600";
  const label = connected
    ? `Codex connected (${status.model})`
    : status.mode === "mock"
    ? "Mock mode (no Codex)"
    : "Codex not authenticated";

  return (
    <span className={`text-xs px-2 py-1 rounded border ${color}`} title={status.detail}>
      ● {label}
    </span>
  );
}
