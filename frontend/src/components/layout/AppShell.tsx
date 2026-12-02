import { useEffect, useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  CheckSquare,
  FlaskConical,
  Menu,
  MessageSquare,
  Play,
  Search,
  Settings,
  Users,
  Workflow,
  X,
} from "lucide-react";
import { fetchHealth } from "../../services/api";
import { useMissionStore } from "../../stores/missionStore";

const DOCK_ITEMS = [
  { to: "/", label: "Canvas", icon: Workflow },
  { to: "/boardroom", label: "Boardroom", icon: MessageSquare },
  { to: "/twin", label: "Twin Lab", icon: FlaskConical },
  { to: "/roster", label: "Roster", icon: Users },
  { to: "/approvals", label: "Approvals", icon: CheckSquare },
];

const MENU_ITEMS = [
  { to: "/audit", label: "Audit Log" },
  { to: "/integrations", label: "Integrations" },
  { to: "/settings", label: "Settings" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const {
    dataSource,
    wsConnected,
    runState,
    commandOpen,
    commandQuery,
    actionPending,
    setCommandOpen,
    setCommandQuery,
    connectLiveFeed,
    loadWorkspace,
    triggerLiveSupplierDelay,
    runCommandInput,
  } = useMissionStore();

  useEffect(() => {
    void loadWorkspace();
    return connectLiveFeed();
  }, [loadWorkspace, connectLiveFeed]);

  const [menuOpen, setMenuOpen] = useState(false);
  const [commandResult, setCommandResult] = useState<string | null>(null);

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
    refetchInterval: 30000,
  });

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen(!commandOpen);
      }
      if (event.key === "Escape") {
        setCommandOpen(false);
        setMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandOpen, setCommandOpen]);

  return (
    <div className="h-screen w-screen flex flex-col bg-[var(--bg)] text-[var(--text)] overflow-hidden">
      <header className="h-12 px-3 sm:px-4 border-b border-[var(--border)] bg-[var(--surface)] flex items-center justify-between gap-2 shrink-0 z-30">
        <div className="flex items-center gap-3 min-w-0">
          <NavLink to="/" className="flex items-center gap-2 shrink-0">
            <span
              className={`w-2.5 h-2.5 rounded-[2px] transition-colors ${
                runState === "running" ? "bg-[var(--accent)]" : "bg-[var(--text)]"
              }`}
            />
            <span className="font-display text-sm font-bold tracking-tight text-[var(--text)]">
              NEXORA
            </span>
          </NavLink>

          <button
            type="button"
            onClick={() => setCommandOpen(true)}
            className="flex items-center gap-2 px-2.5 py-1 text-xs text-[var(--muted)] bg-[var(--bg)] border border-[var(--border)] rounded-[4px] hover:border-[var(--border-strong)] min-w-0 max-w-xs"
          >
            <Search className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">Ask or command...</span>
            <kbd className="hidden sm:inline num text-[10px] px-1 rounded-[4px] border border-[var(--border)] shrink-0">
              Ctrl K
            </kbd>
          </button>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span
            className="hidden md:inline-flex items-center gap-1.5 text-[11px] text-[var(--muted)] px-2 py-0.5 rounded-[4px] border border-[var(--border)]"
            title={health ? `${health.database} · ${health.ai_provider}` : "Checking backend"}
          >
            <Activity
              className={`w-3 h-3 ${health?.database_connected ? "text-[var(--success)]" : "text-[var(--warning)]"}`}
            />
            <span className="num">{health?.database_connected ? "live" : "offline"}</span>
          </span>

          <span className="hidden sm:inline num text-[11px] text-[var(--muted)]">
            {wsConnected ? "live ws" : dataSource === "live" ? "live db" : dataSource}
          </span>

          <button
            type="button"
            onClick={() => void triggerLiveSupplierDelay()}
            disabled={actionPending || runState === "running" || runState === "queued"}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] hover:opacity-90 disabled:opacity-60"
          >
            <Play className="w-3 h-3 fill-current" />
            <span>{runState === "running" || runState === "queued" ? "Running" : "Run"}</span>
          </button>

          <div className="relative">
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-label="Open system menu"
              className="p-1.5 rounded-[4px] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)]"
            >
              {menuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>

            {menuOpen && (
              <div className="absolute right-0 mt-1.5 w-44 surface-panel py-1 shadow-xl z-40">
                <div className="px-3 py-1.5 text-[10px] uppercase tracking-wider text-[var(--muted)] flex items-center gap-1.5">
                  <Settings className="w-3 h-3" /> System
                </div>
                {MENU_ITEMS.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMenuOpen(false)}
                    className="block px-3 py-1.5 text-xs text-[var(--text)] hover:bg-[var(--surface-2)]"
                  >
                    {item.label}
                  </NavLink>
                ))}
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 min-h-0 relative">{children}</main>

      <nav
        aria-label="Mission Control dock"
        className="fixed bottom-3 left-1/2 -translate-x-1/2 z-30 w-[calc(100vw-16px)] sm:w-auto surface-panel px-1 py-1 flex items-center justify-between sm:justify-start gap-0.5 sm:gap-1 shadow-xl"
      >
        {DOCK_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                [
                  "inline-flex items-center justify-center gap-1 sm:gap-1.5 px-1.5 sm:px-2.5 py-1.5 rounded-[4px] text-[11px] sm:text-xs font-medium whitespace-nowrap transition-colors",
                  isActive
                    ? "bg-[var(--surface-2)] text-[var(--accent)] border border-[var(--border-strong)]"
                    : "text-[var(--muted)] hover:text-[var(--text)]",
                ].join(" ")
              }
            >
              <Icon className="w-3 h-3 sm:w-3.5 sm:h-3.5 shrink-0" strokeWidth={1.75} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {commandOpen && (
        <div
          className="fixed inset-0 z-50 bg-black/70 flex items-start justify-center pt-24 px-4"
          onClick={() => setCommandOpen(false)}
        >
          <form
            className="surface-panel w-full max-w-lg p-3 space-y-2.5 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => {
              e.preventDefault();
              setCommandResult(runCommandInput(commandQuery));
            }}
          >
            <div className="flex items-center gap-2 border-b border-[var(--border)] pb-2">
              <Search className="w-4 h-4 text-[var(--accent)]" />
              <input
                autoFocus
                value={commandQuery}
                onChange={(e) => setCommandQuery(e.target.value)}
                placeholder="Try: 'run supplier delay', 'run ticket spike', or 'why did finance object?'"
                className="flex-1 bg-transparent text-xs text-[var(--text)] placeholder:text-[var(--muted)] focus:outline-none"
              />
              <button
                type="submit"
                className="px-2 py-1 text-[11px] font-semibold rounded-[4px] bg-[var(--accent)] text-[#0B0B0C]"
              >
                Execute
              </button>
            </div>
            <div className="flex flex-wrap gap-1.5 text-[11px]">
              {["run supplier delay", "run ticket spike", "why did finance object?"].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setCommandResult(runCommandInput(preset))}
                  className="px-2 py-1 rounded-[4px] bg-[var(--surface-2)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--text)]"
                >
                  {preset}
                </button>
              ))}
            </div>
            {commandResult && (
              <div className="text-[11px] num text-[var(--success)]">{commandResult}</div>
            )}
          </form>
        </div>
      )}
    </div>
  );
}
