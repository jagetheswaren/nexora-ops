import { useEffect, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  Bot,
  CheckSquare,
  FileText,
  GitBranch,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  Plug,
  ScrollText,
  Search,
  Settings,
  Terminal,
  BarChart3,
} from "lucide-react";
import { useUiStore } from "../../stores/uiStore";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

const WORKSPACE_NAV: NavItem[] = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/command", label: "Command Center", icon: Terminal },
  { to: "/agents", label: "Agent Workforce", icon: Bot },
  { to: "/studio", label: "Workflow Studio", icon: GitBranch },
  { to: "/executions", label: "Live Executions", icon: Activity },
];

const OPERATIONS_NAV: NavItem[] = [
  { to: "/approvals", label: "Approvals", icon: CheckSquare },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/audit", label: "Audit Logs", icon: ScrollText },
];

const SYSTEM_NAV: NavItem[] = [{ to: "/settings", label: "Settings", icon: Settings }];

function NavSection({
  title,
  items,
  collapsed,
}: {
  title: string;
  items: NavItem[];
  collapsed: boolean;
}) {
  return (
    <div className="space-y-1">
      {!collapsed && (
        <div className="px-3 py-1 text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
          {title}
        </div>
      )}
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            title={collapsed ? item.label : undefined}
            className={({ isActive }) =>
              [
                "flex items-center gap-2.5 px-3 py-1.5 text-[13px] rounded-[4px] transition-colors",
                isActive
                  ? "bg-[var(--surface-2)] text-[var(--text)] border-l-2 border-[var(--accent)]"
                  : "text-[var(--text-muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)]",
              ].join(" ")
            }
          >
            <Icon className="w-4 h-4 shrink-0" strokeWidth={1.75} />
            {!collapsed && <span className="truncate">{item.label}</span>}
          </NavLink>
        );
      })}
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const { sidebarCollapsed, toggleSidebar, commandPaletteOpen, setCommandPaletteOpen } =
    useUiStore();

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      }
      if (event.key === "Escape" && commandPaletteOpen) {
        setCommandPaletteOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  return (
    <div className="min-h-screen flex bg-[var(--bg)] text-[var(--text)]">
      <aside
        className={[
          "shrink-0 border-r border-[var(--border)] bg-[var(--surface)] flex flex-col transition-[width] duration-150",
          sidebarCollapsed ? "w-14" : "w-56",
        ].join(" ")}
      >
        <div className="h-12 px-3 border-b border-[var(--border)] flex items-center justify-between">
          {!sidebarCollapsed && (
            <span className="text-sm font-semibold tracking-tight text-[var(--text)]">
              NEXORA OPS
            </span>
          )}
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="p-1.5 rounded-[4px] text-[var(--text-muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)]"
          >
            {sidebarCollapsed ? (
              <PanelLeftOpen className="w-4 h-4" strokeWidth={1.75} />
            ) : (
              <PanelLeftClose className="w-4 h-4" strokeWidth={1.75} />
            )}
          </button>
        </div>

        <nav className="flex-1 p-2 space-y-4 overflow-y-auto" aria-label="Primary navigation">
          <NavSection title="Workspace" items={WORKSPACE_NAV} collapsed={sidebarCollapsed} />
          <NavSection title="Operations" items={OPERATIONS_NAV} collapsed={sidebarCollapsed} />
          <NavSection title="System" items={SYSTEM_NAV} collapsed={sidebarCollapsed} />
        </nav>

        {!sidebarCollapsed && (
          <div className="px-3 py-2.5 border-t border-[var(--border)] text-xs text-[var(--text-muted)] flex items-center justify-between">
            <span>Acme Corp</span>
            <span className="num text-[11px]">v0.1.0</span>
          </div>
        )}
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-12 px-4 border-b border-[var(--border)] bg-[var(--surface)] flex items-center justify-between gap-4">
          <button
            type="button"
            onClick={() => setCommandPaletteOpen(true)}
            className="flex items-center gap-2 px-2.5 py-1 text-xs text-[var(--text-muted)] bg-[var(--surface-2)] border border-[var(--border)] rounded-[4px] hover:border-[var(--border-strong)]"
          >
            <Search className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Search commands or runs...</span>
            <kbd className="num text-[11px] px-1 rounded-[4px] border border-[var(--border)]">
              Ctrl K
            </kbd>
          </button>

          <div className="flex items-center gap-3 text-xs text-[var(--text-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[var(--success)]" />
              demo mode
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-6xl w-full mx-auto">{children}</main>
      </div>

      {commandPaletteOpen && (
        <div
          className="fixed inset-0 z-50 bg-black/60 flex items-start justify-center pt-24 px-4"
          onClick={() => setCommandPaletteOpen(false)}
        >
          <div
            className="panel w-full max-w-lg p-4 space-y-2"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-2">
              <span className="text-xs font-medium text-[var(--text)]">Command Palette</span>
              <button
                type="button"
                onClick={() => setCommandPaletteOpen(false)}
                className="text-xs text-[var(--text-muted)] hover:text-[var(--text)]"
              >
                Esc
              </button>
            </div>
            <p className="text-xs text-[var(--text-muted)] py-3">
              Global run search and quick navigation will activate when workflow records are seeded in Milestone 2.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
