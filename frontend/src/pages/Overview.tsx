import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { fetchHealth } from "../services/api";

export function Overview() {
  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-base font-semibold text-[var(--text)]">Operations Overview</h1>
          <p className="text-xs text-[var(--text-muted)]">
            System connectivity and Milestone 1 runtime telemetry
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[var(--accent)] text-[#0F1115] rounded-[4px] hover:opacity-90 disabled:opacity-50 whitespace-nowrap shrink-0"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? "animate-spin" : ""}`} />
          Check Health
        </button>
      </div>

      <section className="panel divide-y divide-[var(--border)]">
        <div className="px-4 py-3 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Backend Service Status
          </h2>
          {data && (
            <span className="inline-flex items-center gap-1.5 text-xs text-[var(--success)] num">
              <span className="w-2 h-2 rounded-full bg-[var(--success)]" />
              {data.status}
            </span>
          )}
        </div>

        {isLoading && (
          <div className="p-4 space-y-2 animate-pulse">
            <div className="h-4 w-48 bg-[var(--surface-2)] rounded-[4px]" />
            <div className="h-4 w-64 bg-[var(--surface-2)] rounded-[4px]" />
          </div>
        )}

        {isError && (
          <div className="p-4 flex items-center justify-between gap-4 text-xs">
            <div className="space-y-1">
              <div className="font-medium text-[var(--danger)]">Backend unreachable</div>
              <div className="text-[var(--text-muted)]">
                {error instanceof Error ? error.message : "Failed to connect to FastAPI service."}
              </div>
            </div>
            <button
              type="button"
              onClick={() => void refetch()}
              className="px-2.5 py-1 border border-[var(--border)] rounded-[4px] hover:bg-[var(--surface-2)]"
            >
              Retry
            </button>
          </div>
        )}

        {data && (
          <dl className="divide-y divide-[var(--border)] text-xs">
            <div className="px-4 py-2.5 flex items-center justify-between gap-4">
              <dt className="text-[var(--text-muted)]">Service</dt>
              <dd className="num text-[var(--text)] text-right">{data.service}</dd>
            </div>
            <div className="px-4 py-2.5 flex items-center justify-between gap-4">
              <dt className="text-[var(--text-muted)]">API Version</dt>
              <dd className="num text-[var(--text)] text-right">{data.version}</dd>
            </div>
            <div className="px-4 py-2.5 flex items-center justify-between gap-4">
              <dt className="text-[var(--text-muted)]">Database Engine</dt>
              <dd className="num text-[var(--text)] text-right">
                {data.database} ({data.database_connected ? "connected" : "disconnected"})
              </dd>
            </div>
            <div className="px-4 py-2.5 flex items-center justify-between gap-4">
              <dt className="text-[var(--text-muted)]">AI Provider Mode</dt>
              <dd className="num text-[var(--text)] text-right">{data.ai_provider}</dd>
            </div>
          </dl>
        )}
      </section>
    </div>
  );
}
