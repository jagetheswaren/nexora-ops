import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { KeyRound, Settings } from "lucide-react";
import {
  fetchHealth,
  fetchIntegrationsStatus,
  setStoredAdminPassword,
  verifyAdminPassword,
} from "../services/api";

export function SettingsPage() {
  const [password, setPassword] = useState("");
  const [authStatus, setAuthStatus] = useState<string | null>(null);

  const { data: health } = useQuery({ queryKey: ["health"], queryFn: fetchHealth });
  const { data: envStatus } = useQuery({
    queryKey: ["integrations-status"],
    queryFn: fetchIntegrationsStatus,
  });

  const handleVerify = async () => {
    setAuthStatus(null);
    try {
      const res = await verifyAdminPassword(password);
      setStoredAdminPassword(password);
      setAuthStatus(`Verified (${res.mode})`);
    } catch (err) {
      setStoredAdminPassword("");
      setAuthStatus(err instanceof Error ? err.message : "Verification failed");
    }
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-4xl mx-auto space-y-4">
      <div>
        <h1 className="font-display text-xl font-semibold text-[var(--text)]">System Settings</h1>
        <p className="text-xs text-[var(--muted)] mt-0.5">
          Runtime database, AI provider chain, and .env admin guard status
        </p>
      </div>

      <section className="surface-panel p-5 space-y-3 text-xs">
        <div className="flex items-center gap-2 font-medium text-[var(--text)] border-b border-[var(--border)] pb-2">
          <Settings className="w-3.5 h-3.5 text-[var(--accent)]" />
          Runtime Environment
        </div>
        <div className="grid grid-cols-2 gap-3 num">
          <div>
            <span className="text-[var(--muted)]">Database:</span>{" "}
            <span className="text-[var(--text)]">{health?.database || "checking"}</span>
          </div>
          <div>
            <span className="text-[var(--muted)]">AI Provider:</span>{" "}
            <span className="text-[var(--text)]">{health?.ai_provider || "checking"}</span>
          </div>
          <div>
            <span className="text-[var(--muted)]">Slack Webhook:</span>{" "}
            <span className="text-[var(--text)]">{envStatus?.slack.status || "checking"}</span>
          </div>
          <div>
            <span className="text-[var(--muted)]">Admin Password:</span>{" "}
            <span className="text-[var(--text)]">{envStatus?.admin_auth.status || "checking"}</span>
          </div>
        </div>
      </section>

      <section className="surface-panel p-5 space-y-3 text-xs">
        <div className="flex items-center gap-2 font-medium text-[var(--text)] border-b border-[var(--border)] pb-2">
          <KeyRound className="w-3.5 h-3.5 text-[var(--accent)]" />
          Admin Access Verification (ADMIN_PASSWORD)
        </div>
        <div className="flex items-center gap-2 max-w-md">
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter ADMIN_PASSWORD (if configured)"
            className="flex-1 bg-[var(--bg)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-[var(--text)]"
          />
          <button
            type="button"
            onClick={() => void handleVerify()}
            className="px-3 py-1.5 rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] font-semibold"
          >
            Verify
          </button>
        </div>
        {authStatus && <div className="num text-[11px] text-[var(--accent)]">{authStatus}</div>}
      </section>
    </div>
  );
}
