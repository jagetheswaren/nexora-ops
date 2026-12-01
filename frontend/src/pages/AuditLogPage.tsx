import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ScrollText, Search } from "lucide-react";
import { fetchAuditLogs } from "../services/api";

export function AuditLogPage() {
  const [query, setQuery] = useState("");
  const { data: logs = [], isLoading } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => fetchAuditLogs(200),
    refetchInterval: 10000,
  });

  const q = query.trim().toLowerCase();
  const filtered = logs.filter(
    (entry) =>
      !q ||
      entry.action.toLowerCase().includes(q) ||
      entry.actor_id.toLowerCase().includes(q) ||
      entry.resource_id.toLowerCase().includes(q),
  );

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-xl font-semibold text-[var(--text)]">Audit Ledger</h1>
          <p className="text-xs text-[var(--muted)] mt-0.5">
            Immutable log of approvals, promotions, overrides, policies, and executions
          </p>
        </div>

        <div className="flex items-center gap-2 bg-[var(--surface)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-xs w-64">
          <Search className="w-3.5 h-3.5 text-[var(--muted)]" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter action, actor, resource..."
            className="bg-transparent text-[var(--text)] placeholder:text-[var(--muted)] focus:outline-none w-full"
          />
        </div>
      </div>

      <div className="surface-panel overflow-x-auto">
        <div className="px-4 py-2.5 border-b border-[var(--border)] flex items-center gap-2 text-xs font-medium">
          <ScrollText className="w-3.5 h-3.5 text-[var(--accent)]" />
          <span>Events ({filtered.length})</span>
        </div>

        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
              <th className="py-2.5 px-4">Timestamp</th>
              <th className="py-2.5 px-4">Action</th>
              <th className="py-2.5 px-4">Actor</th>
              <th className="py-2.5 px-4">Resource</th>
              <th className="py-2.5 px-4">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {filtered.map((row) => (
              <tr key={row.id} className="hover:bg-[var(--surface-2)]/40 align-top">
                <td className="py-2.5 px-4 num text-[11px] text-[var(--muted)] whitespace-nowrap">
                  {new Date(row.created_at).toLocaleString()}
                </td>
                <td className="py-2.5 px-4 num text-[var(--accent)]">{row.action}</td>
                <td className="py-2.5 px-4 num text-[var(--text)]">
                  {row.actor_type}:{row.actor_id}
                </td>
                <td className="py-2.5 px-4 num text-[var(--muted)]">
                  {row.resource_type}/{row.resource_id}
                </td>
                <td className="py-2.5 px-4 num text-[11px] text-[var(--muted)] max-w-md truncate">
                  {JSON.stringify(row.detail_json)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!isLoading && filtered.length === 0 && (
          <div className="p-4 text-xs text-[var(--muted)]">No matching audit entries found.</div>
        )}
      </div>
    </div>
  );
}
