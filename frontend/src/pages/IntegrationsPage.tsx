import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bell, CheckCircle2, Database, Download, Plug, ShieldAlert } from "lucide-react";
import {
  fetchCompanyOverview,
  fetchIntegrationsStatus,
  getOrdersCsvUrl,
  sendSlackNotification,
} from "../services/api";

export function IntegrationsPage() {
  const [title, setTitle] = useState("NEXORA OPS Test Alert");
  const [summary, setSummary] = useState("Supplier A delay mitigation ready for review.");
  const [resultMsg, setResultMsg] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  const { data: status } = useQuery({
    queryKey: ["integrations-status"],
    queryFn: fetchIntegrationsStatus,
  });

  const { data: overview } = useQuery({
    queryKey: ["company-overview"],
    queryFn: fetchCompanyOverview,
  });

  const handleSlackTest = async () => {
    setSending(true);
    setResultMsg(null);
    try {
      const res = await sendSlackNotification({ title, summary });
      setResultMsg(
        res.configured
          ? `Slack notification sent (HTTP ${res.http_status}).`
          : `Not configured: ${res.detail || "Set SLACK_WEBHOOK_URL in backend/.env."}`,
      );
    } catch (err) {
      setResultMsg(err instanceof Error ? err.message : "Failed to notify Slack");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div>
        <h1 className="font-display text-xl font-semibold text-[var(--text)]">
          Integrations &amp; Operations Data
        </h1>
        <p className="text-xs text-[var(--muted)] mt-0.5">
          Environment connector status, Slack incoming webhook, purchase order CSV export, and live
          budgets/inventory
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <section className="surface-panel p-5 space-y-4 text-xs">
          <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
            <span className="font-medium text-[var(--text)] flex items-center gap-2">
              <Bell className="w-3.5 h-3.5 text-[var(--accent)]" />
              Slack Incoming Webhook
            </span>
            <span
              className={`inline-flex items-center gap-1 num text-[11px] ${
                status?.slack.configured ? "text-[var(--success)]" : "text-[var(--warning)]"
              }`}
            >
              {status?.slack.configured ? (
                <CheckCircle2 className="w-3 h-3" />
              ) : (
                <ShieldAlert className="w-3 h-3" />
              )}
              {status?.slack.status || "checking"}
            </span>
          </div>

          <div className="space-y-2">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Alert title"
              className="w-full bg-[var(--bg)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-[var(--text)]"
            />
            <textarea
              rows={2}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="Message summary"
              className="w-full bg-[var(--bg)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-[var(--text)]"
            />
            <button
              type="button"
              disabled={sending}
              onClick={() => void handleSlackTest()}
              className="px-3 py-1.5 rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] font-semibold hover:opacity-90 disabled:opacity-50"
            >
              {sending ? "Sending..." : "Send Slack Notification"}
            </button>
          </div>

          {resultMsg && (
            <div className="p-2.5 rounded-[4px] bg-[var(--bg)] border border-[var(--border)] num text-[11px] text-[var(--text)]">
              {resultMsg}
            </div>
          )}
        </section>

        <section className="surface-panel p-5 space-y-4 text-xs">
          <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
            <span className="font-medium text-[var(--text)] flex items-center gap-2">
              <Plug className="w-3.5 h-3.5 text-[var(--accent)]" />
              Exports &amp; Model Connectors
            </span>
          </div>

          <div className="space-y-2.5">
            <div className="flex items-center justify-between py-1 border-b border-[var(--border)]">
              <span className="text-[var(--muted)]">Gemini API Key</span>
              <span className="num text-[var(--text)]">
                {status?.gemini.status || "not_configured"}
              </span>
            </div>
            <div className="flex items-center justify-between py-1 border-b border-[var(--border)]">
              <span className="text-[var(--muted)]">Ollama Local Endpoint</span>
              <span className="num text-[var(--text)]">
                {status?.ollama.base_url || "http://localhost:11434"}
              </span>
            </div>
            <div className="flex items-center justify-between py-1 border-b border-[var(--border)]">
              <span className="text-[var(--muted)]">Admin Password Auth</span>
              <span className="num text-[var(--text)]">
                {status?.admin_auth.status || "not_configured"}
              </span>
            </div>
          </div>

          <div className="pt-2">
            <a
              href={getOrdersCsvUrl()}
              download="nexora_purchase_orders.csv"
              className="inline-flex items-center gap-2 px-3 py-2 rounded-[4px] border border-[var(--border)] bg-[var(--surface-2)] text-[var(--text)] hover:border-[var(--accent)]/60"
            >
              <Download className="w-3.5 h-3.5 text-[var(--accent)]" />
              Export Purchase Orders (.csv)
            </a>
          </div>
        </section>
      </div>

      {overview && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
          <section className="surface-panel p-4 space-y-3">
            <div className="flex items-center gap-2 font-medium text-[var(--text)] border-b border-[var(--border)] pb-2">
              <Database className="w-3.5 h-3.5 text-[var(--accent)]" />
              Department Budgets ({overview.budgets.length})
            </div>
            <div className="divide-y divide-[var(--border)]">
              {overview.budgets.map((b) => (
                <div key={b.department} className="py-2 flex items-center justify-between">
                  <span className="text-[var(--text)]">{b.department}</span>
                  <span className="num text-[var(--muted)]">
                    ${b.remaining_usd.toLocaleString()} left / ${b.total_usd.toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="surface-panel p-4 space-y-3">
            <div className="flex items-center gap-2 font-medium text-[var(--text)] border-b border-[var(--border)] pb-2">
              <Database className="w-3.5 h-3.5 text-[var(--warning)]" />
              Low-Stock Watchlist ({overview.low_stock_items.length})
            </div>
            <div className="divide-y divide-[var(--border)]">
              {overview.low_stock_items.map((item) => (
                <div key={item.sku} className="py-2 flex items-center justify-between">
                  <span className="text-[var(--text)]">
                    <span className="num text-[var(--accent)]">{item.sku}</span> · {item.name}
                  </span>
                  <span className="num text-[var(--warning)]">
                    {item.on_hand} units ({item.days_of_stock}d)
                  </span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
