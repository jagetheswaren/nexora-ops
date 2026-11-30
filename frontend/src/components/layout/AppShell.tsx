import { useEffect, useState, type ReactNode } from "react";
import { Menu, PanelLeftClose, PanelLeftOpen, Search, X } from "lucide-react";
import { useUiStore } from "../../stores/uiStore";
import { SidebarNav } from "./SidebarNav";

export function AppShell({ children }: { children: ReactNode }) {
  const { sidebarCollapsed, toggleSidebar, commandPaletteOpen, setCommandPaletteOpen } =
    useUiStore();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      }
      if (event.key === "Escape") {
        setCommandPaletteOpen(false);
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  return (
    <div className="min-h-screen flex bg-[var(--bg)] text-[var(--text)] overflow-x-hidden">
      <aside
        className={[
          "hidden md:flex shrink-0 border-r border-[var(--border)] bg-[var(--surface)] flex-col transition-[width] duration-150",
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

        <SidebarNav collapsed={sidebarCollapsed} />

        {!sidebarCollapsed && (
          <div className="px-3 py-2.5 border-t border-[var(--border)] text-xs text-[var(--text-muted)] flex items-center justify-between">
            <span>Acme Corp</span>
            <span className="num text-[11px]">v0.1.0</span>
          </div>
        )}
      </aside>

      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden flex"
          onClick={() => setMobileMenuOpen(false)}
        >
          <aside
            className="w-60 h-full bg-[var(--surface)] border-r border-[var(--border)] flex flex-col"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="h-12 px-3 border-b border-[var(--border)] flex items-center justify-between">
              <span className="text-sm font-semibold tracking-tight">NEXORA OPS</span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="p-1.5 rounded-[4px] text-[var(--text-muted)] hover:text-[var(--text)]"
              >
                <X className="w-4 h-4" strokeWidth={1.75} />
              </button>
            </div>
            <SidebarNav onNavigate={() => setMobileMenuOpen(false)} />
            <div className="px-3 py-2.5 border-t border-[var(--border)] text-xs text-[var(--text-muted)] flex items-center justify-between">
              <span>Acme Corp</span>
              <span className="num text-[11px]">v0.1.0</span>
            </div>
          </aside>
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-12 px-3 md:px-4 border-b border-[var(--border)] bg-[var(--surface)] flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="md:hidden p-1.5 rounded-[4px] text-[var(--text-muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)] shrink-0"
            >
              <Menu className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button
              type="button"
              onClick={() => setCommandPaletteOpen(true)}
              className="flex items-center gap-2 px-2.5 py-1 text-xs text-[var(--text-muted)] bg-[var(--surface-2)] border border-[var(--border)] rounded-[4px] hover:border-[var(--border-strong)] min-w-0"
            >
              <Search className="w-3.5 h-3.5 shrink-0" strokeWidth={1.75} />
              <span className="truncate">Search commands or runs...</span>
              <kbd className="hidden sm:inline num text-[11px] px-1 rounded-[4px] border border-[var(--border)] shrink-0">
                Ctrl K
              </kbd>
            </button>
          </div>

          <div className="flex items-center gap-2 text-xs text-[var(--text-muted)] whitespace-nowrap shrink-0">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-[var(--success)] shrink-0" />
              demo mode
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-6xl w-full mx-auto min-w-0">{children}</main>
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
