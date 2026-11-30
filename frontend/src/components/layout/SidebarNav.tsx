import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  CheckSquare,
  FileText,
  GitBranch,
  LayoutDashboard,
  Plug,
  ScrollText,
  Settings,
  Terminal,
} from "lucide-react";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Workspace",
    items: [
      { to: "/", label: "Overview", icon: LayoutDashboard },
      { to: "/command", label: "Command Center", icon: Terminal },
      { to: "/agents", label: "Agent Workforce", icon: Bot },
      { to: "/studio", label: "Workflow Studio", icon: GitBranch },
      { to: "/executions", label: "Live Executions", icon: Activity },
    ],
  },
  {
    title: "Operations",
    items: [
      { to: "/approvals", label: "Approvals", icon: CheckSquare },
      { to: "/integrations", label: "Integrations", icon: Plug },
      { to: "/analytics", label: "Analytics", icon: BarChart3 },
      { to: "/reports", label: "Reports", icon: FileText },
      { to: "/audit", label: "Audit Logs", icon: ScrollText },
    ],
  },
  {
    title: "System",
    items: [{ to: "/settings", label: "Settings", icon: Settings }],
  },
];

export function SidebarNav({
  collapsed = false,
  onNavigate,
}: {
  collapsed?: boolean;
  onNavigate?: () => void;
}) {
  return (
    <nav className="flex-1 p-2 space-y-4 overflow-y-auto" aria-label="Primary navigation">
      {NAV_GROUPS.map((group) => (
        <div key={group.title} className="space-y-1">
          {!collapsed && (
            <div className="px-3 py-1 text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
              {group.title}
            </div>
          )}
          {group.items.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={onNavigate}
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
      ))}
    </nav>
  );
}
