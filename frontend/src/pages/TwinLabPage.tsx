import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FlaskConical, Sliders } from "lucide-react";
import { runTwinWhatIf } from "../services/api";

export function TwinLabPage() {
  const [scenario, setScenario] = useState<"supplier_delay" | "ticket_spike">("supplier_delay");
  const [delayDays, setDelayDays] = useState(9);
  const [expediteQty, setExpediteQty] = useState(120);
  const [proposedCost, setProposedCost] = useState(4400);
  const [openTickets, setOpenTickets] = useState(42);
  const [spikeMultiplier, setSpikeMultiplier] = useState(3.0);
  const [staffAssigned, setStaffAssigned] = useState(3);
  const [overtimeCost, setOvertimeCost] = useState(480);

  const { data: sim, isFetching } = useQuery({
    queryKey: [
      "twin-what-if",
      scenario,
      delayDays,
      expediteQty,
      proposedCost,
      openTickets,
      spikeMultiplier,
      staffAssigned,
      overtimeCost,
    ],
    queryFn: () =>
      runTwinWhatIf(
        scenario === "supplier_delay"
          ? {
              scenario,
              delay_days: delayDays,
              expedite_qty: expediteQty,
              proposed_cost_usd: proposedCost,
            }
          : {
              scenario,
              open_tickets: openTickets,
              spike_multiplier: spikeMultiplier,
              staff_assigned: staffAssigned,
              shift_hours: 4,
              overtime_cost_usd: overtimeCost,
            },
      ),
  });

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-xl font-semibold text-[var(--text)]">Digital Twin Lab</h1>
          <p className="text-xs text-[var(--muted)] mt-0.5">
            Seeded 1,000-run Monte Carlo what-if simulation backed by POST /api/v1/twin/what-if
          </p>
        </div>

        <div className="flex items-center gap-1.5">
          {(["supplier_delay", "ticket_spike"] as const).map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setScenario(s)}
              className={`px-3 py-1.5 rounded-[4px] text-xs font-medium border ${
                scenario === s
                  ? "bg-[var(--surface-2)] text-[var(--accent)] border-[var(--accent)]/60"
                  : "border-[var(--border)] text-[var(--muted)] hover:text-[var(--text)]"
              }`}
            >
              {s === "supplier_delay" ? "Supplier Delay" : "Ticket Spike"}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <section className="surface-panel p-5 space-y-4">
          <div className="flex items-center gap-2 text-xs font-medium text-[var(--text)] border-b border-[var(--border)] pb-2.5">
            <Sliders className="w-3.5 h-3.5 text-[var(--accent)]" />
            Simulation Parameters
          </div>

          {scenario === "supplier_delay" ? (
            <div className="space-y-4 text-xs">
              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Primary Delay (days)</span>
                  <span className="num text-[var(--text)]">{delayDays}d</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={21}
                  value={delayDays}
                  onChange={(e) => setDelayDays(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>

              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Backup Expedite Qty</span>
                  <span className="num text-[var(--text)]">{expediteQty} units</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={300}
                  step={10}
                  value={expediteQty}
                  onChange={(e) => setExpediteQty(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>

              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Proposed Cost (USD)</span>
                  <span className="num text-[var(--text)]">${proposedCost.toLocaleString()}</span>
                </div>
                <input
                  type="range"
                  min={500}
                  max={12000}
                  step={100}
                  value={proposedCost}
                  onChange={(e) => setProposedCost(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>
            </div>
          ) : (
            <div className="space-y-4 text-xs">
              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Open Tickets</span>
                  <span className="num text-[var(--text)]">{openTickets}</span>
                </div>
                <input
                  type="range"
                  min={10}
                  max={120}
                  value={openTickets}
                  onChange={(e) => setOpenTickets(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>

              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Spike Multiplier</span>
                  <span className="num text-[var(--text)]">{spikeMultiplier.toFixed(1)}x</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={6}
                  step={0.5}
                  value={spikeMultiplier}
                  onChange={(e) => setSpikeMultiplier(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>

              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Standby Staff Assigned</span>
                  <span className="num text-[var(--text)]">{staffAssigned} agents</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={12}
                  value={staffAssigned}
                  onChange={(e) => setStaffAssigned(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>

              <label className="block space-y-1">
                <div className="flex justify-between">
                  <span className="text-[var(--muted)]">Overtime Cost</span>
                  <span className="num text-[var(--text)]">${overtimeCost.toLocaleString()}</span>
                </div>
                <input
                  type="range"
                  min={160}
                  max={4000}
                  step={80}
                  value={overtimeCost}
                  onChange={(e) => setOvertimeCost(Number(e.target.value))}
                  className="w-full accent-[var(--accent)]"
                />
              </label>
            </div>
          )}
        </section>

        <section className="lg:col-span-2 surface-panel p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5 text-xs">
            <span className="font-medium text-[var(--text)] flex items-center gap-2">
              <FlaskConical className="w-3.5 h-3.5 text-[var(--accent)]" />
              Monte Carlo Forecast Output
            </span>
            <span className="num text-[var(--muted)]">{isFetching ? "simulating..." : "1,000 runs"}</span>
          </div>

          {sim && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-4 rounded-[4px] bg-[var(--bg)] border border-[var(--border)]">
                <div className="text-[var(--muted)]">Risk Score</div>
                <div className="num text-xl font-semibold text-[var(--accent)] mt-1">
                  {sim.before_risk} → {sim.after_risk}
                </div>
              </div>
              <div className="p-4 rounded-[4px] bg-[var(--bg)] border border-[var(--border)]">
                <div className="text-[var(--muted)]">
                  {scenario === "supplier_delay" ? "Stockout Risk" : "SLA Breach Risk"}
                </div>
                <div className="num text-xl font-semibold text-[var(--success)] mt-1">
                  {sim.stockout_before_pct}% → {sim.stockout_after_pct}%
                </div>
              </div>
              <div className="p-4 rounded-[4px] bg-[var(--bg)] border border-[var(--border)]">
                <div className="text-[var(--muted)]">
                  {scenario === "supplier_delay" ? "Stock Runway" : "Backlog Hours"}
                </div>
                <div className="num text-xl font-semibold text-[var(--text)] mt-1">
                  {sim.days_of_stock_before} → {sim.days_of_stock_after}
                </div>
              </div>
              <div className="p-4 rounded-[4px] bg-[var(--bg)] border border-[var(--border)]">
                <div className="text-[var(--muted)]">Cost &amp; Delta</div>
                <div className="num text-xl font-semibold text-[var(--text)] mt-1">
                  ${sim.cost_usd.toLocaleString()}
                </div>
                <div className="num text-[11px] text-[var(--muted)]">
                  {sim.cost_delta_pct > 0 ? "+" : ""}
                  {sim.cost_delta_pct}% · {Math.round(sim.confidence * 100)}% conf
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
